import random
import string
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import EntityNotFound, InsufficientStock, InvalidCoupon, ShopSphereException
from app.models.coupon import Coupon, CouponUsage
from app.models.inventory import InventoryAction, InventoryTransaction
from app.models.order import Order, OrderEvent, OrderItem, OrderStatus, PaymentStatus
from app.models.payment import PaymentMethod
from app.models.product import ProductVariant
from app.models.user import Address, User
from app.schemas.order import CreateOrderRequest
from app.services.cart import CartService
from app.services.coupon import CouponService

def generate_order_number() -> str:
    timestamp = datetime.now().strftime("%Y%m%d")
    random_str = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"SP-{timestamp}-{random_str}"

class CheckoutService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.cart_service = CartService(session)
        self.coupon_service = CouponService(session)

    async def execute_checkout(self, user_id: UUID, data: CreateOrderRequest) -> Order:
        """
        Execute an atomic checkout with row-level locking for concurrency safety.
        Guarantees ACID transactions:
        1. Validates shipping address and creates a permanent snapshot
        2. Acquires row-level pessimistic lock (with_for_update) on each variant to prevent overselling
        3. Recalculates all pricing server-side
        4. Validates coupon constraints and records usage
        5. Atomically deducts inventory and logs InventoryTransaction
        6. Creates Order, OrderItems (snapshots), and OrderEvent (PLACED)
        7. Empties the user's cart if checking out from cart
        """
        # 1. Fetch & Snapshot Shipping Address
        address = await self.session.get(Address, data.shipping_address_id)
        if not address or address.user_id != user_id:
            raise EntityNotFound(message="Shipping address not found")

        shipping_snapshot = {
            "full_name": address.full_name,
            "phone_number": address.phone_number,
            "address_line1": address.address_line1,
            "address_line2": address.address_line2,
            "city": address.city,
            "state": address.state,
            "postal_code": address.postal_code,
            "country": address.country,
        }

        # 2. Gather checkout items
        items_to_process: list[tuple[UUID, int]] = []
        if data.from_cart:
            cart = await self.cart_service.get_or_create_cart(user_id)
            if not cart.items:
                raise ShopSphereException(message="Your cart is empty")
            for ci in cart.items:
                items_to_process.append((ci.variant_id, ci.quantity))
        else:
            if not data.direct_item:
                raise ShopSphereException(message="No item specified for direct checkout")
            items_to_process.append((data.direct_item.variant_id, data.direct_item.quantity))

        # 3. Lock Variants with SELECT ... FOR UPDATE & check stock
        # Sort variant IDs to prevent deadlock when multiple users checkout overlapping items
        items_to_process.sort(key=lambda x: str(x[0]))

        order_items_to_create: list[OrderItem] = []
        subtotal = 0.0

        for variant_id, quantity in items_to_process:
            # Row-level lock on the variant
            # Note: with_for_update() is standard in PostgreSQL
            stmt = (
                select(ProductVariant)
                .where(ProductVariant.id == variant_id)
                .options(selectinload(ProductVariant.product).selectinload(ProductVariant.product.property.mapper.class_.images))
                .with_for_update()
            )
            variant = await self.session.scalar(stmt)
            if not variant or not variant.is_active:
                raise EntityNotFound(message=f"Product variant {variant_id} is unavailable")

            if variant.stock_quantity < quantity:
                raise InsufficientStock(
                    message=f"Insufficient stock for '{variant.title}'. Available: {variant.stock_quantity}, Requested: {quantity}"
                )

            # Atomic stock deduction
            variant.stock_quantity -= quantity

            product = variant.product
            item_price = variant.price
            item_subtotal = round(item_price * quantity, 2)
            subtotal += item_subtotal

            img_url = product.images[0].image_url if (product and product.images) else None

            # Prepare OrderItem snapshot
            order_item = OrderItem(
                product_id=product.id if product else None,
                variant_id=variant.id,
                product_title=product.title if product else "Product",
                variant_title=variant.title,
                sku=variant.sku,
                image_url=img_url,
                unit_price=item_price,
                quantity=quantity,
                subtotal=item_subtotal,
            )
            order_items_to_create.append(order_item)

            # Audit stock change
            inv_trans = InventoryTransaction(
                variant_id=variant.id,
                quantity_change=-quantity,
                action=InventoryAction.PURCHASE,
                notes=f"Checkout for user {user_id}",
            )
            self.session.add(inv_trans)

        subtotal = round(subtotal, 2)

        # 4. Coupon Validation & Discount
        discount_amount = 0.0
        applied_coupon: Optional[Coupon] = None
        if data.coupon_code:
            coupon_val = await self.coupon_service.validate_coupon(data.coupon_code, user_id, subtotal)
            if not coupon_val.valid:
                raise InvalidCoupon(message=coupon_val.message)
            discount_amount = coupon_val.calculated_discount
            applied_coupon = await self.coupon_service.get_by_code(data.coupon_code)
            applied_coupon.times_used += 1

        # 5. Financial calculations
        taxable_amount = max(0.0, subtotal - discount_amount)
        tax_amount = round(taxable_amount * 0.08, 2) if taxable_amount > 0 else 0.0
        shipping_fee = 0.0 if (subtotal >= 50.0 or subtotal == 0.0) else 5.99
        total_amount = round(taxable_amount + tax_amount + shipping_fee, 2)

        # 6. Create Order
        order = Order(
            order_number=generate_order_number(),
            customer_id=user_id,
            coupon_id=applied_coupon.id if applied_coupon else None,
            shipping_address_snapshot=shipping_snapshot,
            subtotal=subtotal,
            discount_amount=discount_amount,
            shipping_fee=shipping_fee,
            tax_amount=tax_amount,
            total_amount=total_amount,
            order_status=OrderStatus.PLACED,
            payment_status=PaymentStatus.PENDING,
            notes=data.notes,
        )
        self.session.add(order)
        await self.session.flush()

        # Link order items
        for oi in order_items_to_create:
            oi.order_id = order.id
            self.session.add(oi)

        # Record CouponUsage
        if applied_coupon:
            usage = CouponUsage(coupon_id=applied_coupon.id, user_id=user_id, order_id=order.id)
            self.session.add(usage)

        # Create Initial Order Event (PLACED)
        initial_event = OrderEvent(
            order_id=order.id,
            status=OrderStatus.PLACED,
            description="Order placed successfully by customer",
            location=shipping_snapshot.get("city", "Warehouse"),
        )
        self.session.add(initial_event)

        # 7. Clear Cart if order was placed from cart
        if data.from_cart:
            await self.cart_service.clear_cart(user_id)

        # Commit everything in a single ACID transaction
        await self.session.commit()
        await self.session.refresh(order)
        return order
