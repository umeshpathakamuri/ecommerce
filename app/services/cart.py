from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import EntityNotFound, InsufficientStock
from app.models.cart import Cart, CartItem
from app.models.product import ProductVariant
from app.schemas.cart import AddToCartRequest, CartItemDetail, CartResponse, UpdateCartItemRequest

class CartService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_cart(self, user_id: UUID) -> Cart:
        stmt = (
            select(Cart)
            .where(Cart.user_id == user_id)
            .options(
                selectinload(Cart.items).selectinload(CartItem.variant).selectinload(ProductVariant.product).selectinload(ProductVariant.product.property.mapper.class_.images)
            )
        )
        cart = await self.session.scalar(stmt)
        if not cart:
            cart = Cart(user_id=user_id)
            self.session.add(cart)
            await self.session.commit()
            cart = await self.session.scalar(stmt)
        return cart

    async def get_cart_response(self, user_id: UUID) -> CartResponse:
        cart = await self.get_or_create_cart(user_id)
        
        details: list[CartItemDetail] = []
        subtotal = 0.0

        for item in cart.items:
            variant = item.variant
            if not variant or not variant.is_active:
                continue

            product = variant.product
            # Check for primary image
            img_url = None
            if product and product.images:
                img_url = product.images[0].image_url

            item_subtotal = round(variant.price * item.quantity, 2)
            subtotal += item_subtotal

            details.append(
                CartItemDetail(
                    id=item.id,
                    cart_id=cart.id,
                    variant_id=variant.id,
                    quantity=item.quantity,
                    product_title=product.title if product else "Product",
                    variant_title=variant.title,
                    sku=variant.sku,
                    price=variant.price,
                    image_url=img_url,
                    stock_quantity=variant.stock_quantity,
                    subtotal=item_subtotal,
                )
            )

        subtotal = round(subtotal, 2)
        # Calculate standard estimated taxes (e.g. 8%) and shipping ($5 standard, free over $50)
        tax = round(subtotal * 0.08, 2) if subtotal > 0 else 0.0
        shipping = 0.0 if (subtotal >= 50.0 or subtotal == 0.0) else 5.99
        total = round(subtotal + tax + shipping, 2)

        return CartResponse(
            id=cart.id,
            user_id=cart.user_id,
            items=details,
            subtotal=subtotal,
            estimated_tax=tax,
            estimated_shipping=shipping,
            estimated_total=total,
            item_count=sum(i.quantity for i in details),
        )

    async def add_item(self, user_id: UUID, data: AddToCartRequest) -> CartResponse:
        cart = await self.get_or_create_cart(user_id)
        variant = await self.session.get(ProductVariant, data.variant_id)
        if not variant or not variant.is_active:
            raise EntityNotFound(message="Selected product variant not found or unavailable")

        # Check existing cart item
        existing_item = next((item for item in cart.items if item.variant_id == variant.id), None)
        new_quantity = data.quantity + (existing_item.quantity if existing_item else 0)

        if variant.stock_quantity < new_quantity:
            raise InsufficientStock(
                message=f"Only {variant.stock_quantity} items currently in stock for {variant.title}"
            )

        if existing_item:
            existing_item.quantity = new_quantity
        else:
            new_item = CartItem(cart_id=cart.id, variant_id=variant.id, quantity=data.quantity)
            self.session.add(new_item)

        await self.session.commit()
        return await self.get_cart_response(user_id)

    async def update_item_quantity(self, user_id: UUID, item_id: UUID, data: UpdateCartItemRequest) -> CartResponse:
        cart = await self.get_or_create_cart(user_id)
        item = next((i for i in cart.items if i.id == item_id), None)
        if not item:
            raise EntityNotFound(message="Cart item not found")

        variant = item.variant
        if variant.stock_quantity < data.quantity:
            raise InsufficientStock(
                message=f"Only {variant.stock_quantity} items in stock for {variant.title}"
            )

        item.quantity = data.quantity
        await self.session.commit()
        return await self.get_cart_response(user_id)

    async def remove_item(self, user_id: UUID, item_id: UUID) -> CartResponse:
        cart = await self.get_or_create_cart(user_id)
        item = next((i for i in cart.items if i.id == item_id), None)
        if item:
            await self.session.delete(item)
            await self.session.commit()
        return await self.get_cart_response(user_id)

    async def clear_cart(self, user_id: UUID) -> None:
        cart = await self.get_or_create_cart(user_id)
        for item in cart.items:
            await self.session.delete(item)
        await self.session.commit()
