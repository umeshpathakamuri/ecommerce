from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

class AddToCartRequest(BaseModel):
    variant_id: UUID
    quantity: int = Field(default=1, ge=1)

class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(..., ge=1)

class CartItemDetail(BaseModel):
    id: UUID
    cart_id: UUID
    variant_id: UUID
    quantity: int
    product_title: str
    variant_title: str
    sku: str
    price: float
    image_url: Optional[str] = None
    stock_quantity: int
    subtotal: float

class CartResponse(BaseModel):
    id: UUID
    user_id: UUID
    items: List[CartItemDetail] = []
    subtotal: float = 0.0
    estimated_tax: float = 0.0
    estimated_shipping: float = 0.0
    estimated_total: float = 0.0
    item_count: int = 0
