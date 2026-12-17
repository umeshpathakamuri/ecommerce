from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.order import OrderStatus, PaymentStatus
from app.models.payment import PaymentMethod

# Checkout & Order Creation
class CheckoutItemRequest(BaseModel):
    variant_id: UUID
    quantity: int = Field(..., ge=1)

class CreateOrderRequest(BaseModel):
    shipping_address_id: UUID
    billing_address_id: Optional[UUID] = None
    coupon_code: Optional[str] = None
    payment_method: PaymentMethod = PaymentMethod.MOCK_CARD
    notes: Optional[str] = None
    # If checking out directly or from cart:
    from_cart: bool = True
    direct_item: Optional[CheckoutItemRequest] = None

class OrderItemResponse(BaseModel):
    id: UUID
    product_id: Optional[UUID] = None
    variant_id: Optional[UUID] = None
    product_title: str
    variant_title: str
    sku: str
    image_url: Optional[str] = None
    unit_price: float
    quantity: int
    subtotal: float

    class Config:
        from_attributes = True

class OrderEventResponse(BaseModel):
    id: UUID
    status: OrderStatus
    description: str
    location: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class OrderResponse(BaseModel):
    id: UUID
    order_number: str
    customer_id: UUID
    order_status: OrderStatus
    payment_status: PaymentStatus
    subtotal: float
    discount_amount: float
    shipping_fee: float
    tax_amount: float
    total_amount: float
    shipping_address_snapshot: Dict[str, Any]
    billing_address_snapshot: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemResponse] = []
    events: List[OrderEventResponse] = []

    class Config:
        from_attributes = True

class UpdateOrderStatusRequest(BaseModel):
    status: OrderStatus
    description: Optional[str] = None
    location: Optional[str] = None

class CancelOrderRequest(BaseModel):
    reason: Optional[str] = None
