from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel

class AddToWishlistRequest(BaseModel):
    product_id: UUID

class WishlistItemDetail(BaseModel):
    id: UUID
    product_id: UUID
    product_title: str
    brand: str
    base_price: float
    discount_percentage: float
    rating_average: float
    image_url: Optional[str] = None
    created_at: datetime

class WishlistResponse(BaseModel):
    id: UUID
    user_id: UUID
    items: List[WishlistItemDetail] = []
    item_count: int = 0
