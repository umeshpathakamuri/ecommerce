from typing import List
from uuid import UUID
from fastapi import APIRouter, BackgroundTasks, status
from app.api.dependencies import CurrentUserDep, DbDep, SellerDep
from app.schemas.order import (
    CancelOrderRequest,
    CreateOrderRequest,
    OrderResponse,
    UpdateOrderStatusRequest,
)
from app.services.checkout import CheckoutService
from app.services.order import OrderService
from app.workers.tasks import send_order_confirmation_notification, send_order_status_update

router = APIRouter(prefix="/orders", tags=["Orders & Checkout"])

@router.post("/checkout", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def checkout(
    data: CreateOrderRequest,
    current_user: CurrentUserDep,
    db: DbDep,
    background_tasks: BackgroundTasks,
):
    """
    Execute atomic checkout:
    - Row-level locking on inventory
    - Server-side price recalculation
    - Coupon application
    - Order & OrderItem historical snapshot creation
    - Initial order tracking event dispatch
    """
    checkout_service = CheckoutService(db)
    order = await checkout_service.execute_checkout(current_user.id, data)

    # Dispatch background notification
    try:
        background_tasks.add_task(
            send_order_confirmation_notification,
            order.order_number,
            current_user.email,
            order.total_amount,
        )
    except Exception:
        pass

    return order

@router.get("", response_model=List[OrderResponse])
async def list_my_orders(current_user: CurrentUserDep, db: DbDep):
    """Retrieve all past orders placed by the current customer."""
    service = OrderService(db)
    return await service.list_user_orders(current_user.id)

@router.get("/{id_or_number}", response_model=OrderResponse)
async def get_order_details(id_or_number: str, db: DbDep):
    """Retrieve complete order details and chronological tracking event timeline."""
    service = OrderService(db)
    try:
        order_id = UUID(id_or_number)
        return await service.get_by_id(order_id)
    except ValueError:
        return await service.get_by_order_number(id_or_number)

@router.post("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: UUID,
    data: CancelOrderRequest,
    current_user: CurrentUserDep,
    db: DbDep,
):
    """Cancel an eligible order (prior to shipping) and automatically restock inventory."""
    service = OrderService(db)
    is_admin = (current_user.role.value == "ADMIN")
    return await service.cancel_order(current_user.id, order_id, data, is_admin=is_admin)

@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: UUID,
    data: UpdateOrderStatusRequest,
    seller_or_admin: SellerDep,
    db: DbDep,
    background_tasks: BackgroundTasks,
):
    """
    Seller/Admin: Progress order status along the lifecycle state machine:
    PLACED -> CONFIRMED -> PACKED -> SHIPPED -> OUT_FOR_DELIVERY -> DELIVERED.
    """
    service = OrderService(db)
    updated_order = await service.update_status(order_id, data)

    try:
        customer_email = updated_order.customer.email if updated_order.customer else "customer@example.com"
        background_tasks.add_task(
            send_order_status_update,
            updated_order.order_number,
            customer_email,
            data.status.value,
            data.description or "Status updated",
        )
    except Exception:
        pass

    return updated_order
