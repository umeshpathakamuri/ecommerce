from typing import List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import EntityNotFound, ForbiddenAction, InvalidOrderStatusTransition
from app.models.inventory import InventoryAction, InventoryTransaction
from app.models.order import Order, OrderEvent, OrderItem, OrderStatus, PaymentStatus
from app.models.product import ProductVariant
from app.schemas.order import CancelOrderRequest, UpdateOrderStatusRequest

# Valid transitions state machine
VALID_TRANSITIONS = {
    OrderStatus.PLACED: [OrderStatus.CONFIRMED, OrderStatus.CANCELLED],
    OrderStatus.CONFIRMED: [OrderStatus.PACKED, OrderStatus.CANCELLED],
    OrderStatus.PACKED: [OrderStatus.SHIPPED, OrderStatus.CANCELLED],
    OrderStatus.SHIPPED: [OrderStatus.OUT_FOR_DELIVERY],
    OrderStatus.OUT_FOR_DELIVERY: [OrderStatus.DELIVERED],
    OrderStatus.DELIVERED: [OrderStatus.RETURN_REQUESTED],
    OrderStatus.RETURN_REQUESTED: [OrderStatus.RETURNED],
    OrderStatus.RETURNED: [OrderStatus.REFUNDED],
    OrderStatus.CANCELLED: [],
    OrderStatus.REFUNDED: [],
}

class OrderService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, order_id: UUID) -> Order:
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.events),
                selectinload(Order.payment),
            )
        )
        order = await self.session.scalar(stmt)
        if not order:
            raise EntityNotFound(message="Order not found")
        return order

    async def get_by_order_number(self, order_number: str) -> Order:
        stmt = (
            select(Order)
            .where(Order.order_number == order_number.strip())
            .options(
                selectinload(Order.items),
                selectinload(Order.events),
                selectinload(Order.payment),
            )
        )
        order = await self.session.scalar(stmt)
        if not order:
            raise EntityNotFound(message=f"Order {order_number} not found")
        return order

    async def list_user_orders(self, user_id: UUID) -> List[Order]:
        stmt = (
            select(Order)
            .where(Order.customer_id == user_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.events),
            )
            .order_by(Order.created_at.desc())
        )
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def update_status(self, order_id: UUID, data: UpdateOrderStatusRequest) -> Order:
        order = await self.get_by_id(order_id)
        current_status = order.order_status
        new_status = data.status

        # Validate transition against state machine
        allowed_next = VALID_TRANSITIONS.get(current_status, [])
        if new_status not in allowed_next:
            raise InvalidOrderStatusTransition(
                message=f"Cannot transition order from {current_status.value} to {new_status.value}. Allowed: {[s.value for s in allowed_next]}"
            )

        order.order_status = new_status

        # Record OrderEvent in audit trail
        desc = data.description or f"Order status updated to {new_status.value}"
        event = OrderEvent(
            order_id=order.id,
            status=new_status,
            description=desc,
            location=data.location or order.shipping_address_snapshot.get("city", "Facility"),
        )
        self.session.add(event)

        # If delivered, update delivery details if appropriate
        await self.session.commit()
        await self.session.refresh(order)
        return order

    async def cancel_order(self, user_id: UUID, order_id: UUID, data: CancelOrderRequest, is_admin: bool = False) -> Order:
        order = await self.get_by_id(order_id)
        if not is_admin and order.customer_id != user_id:
            raise ForbiddenAction(message="You can only cancel your own orders")

        # Cancellation is only allowed before shipping
        if order.order_status not in [OrderStatus.PLACED, OrderStatus.CONFIRMED, OrderStatus.PACKED]:
            raise InvalidOrderStatusTransition(
                message=f"Orders cannot be cancelled once they have reached '{order.order_status.value}'"
            )

        order.order_status = OrderStatus.CANCELLED
        if order.payment_status == PaymentStatus.SUCCESS:
            order.payment_status = PaymentStatus.REFUNDED

        # Restock inventory
        for item in order.items:
            if item.variant_id:
                variant = await self.session.get(ProductVariant, item.variant_id)
                if variant:
                    variant.stock_quantity += item.quantity
                    inv = InventoryTransaction(
                        variant_id=variant.id,
                        quantity_change=item.quantity,
                        action=InventoryAction.RETURN,
                        order_id=order.id,
                        notes=f"Restock from cancelled order {order.order_number}",
                    )
                    self.session.add(inv)

        reason_text = f"Cancelled by {'Admin' if is_admin else 'Customer'}: {data.reason or 'No reason provided'}"
        event = OrderEvent(
            order_id=order.id,
            status=OrderStatus.CANCELLED,
            description=reason_text,
            location=order.shipping_address_snapshot.get("city", "Customer Request"),
        )
        self.session.add(event)

        await self.session.commit()
        await self.session.refresh(order)
        return order
