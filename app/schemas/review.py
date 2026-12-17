from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field

class ReviewCreate(BaseModel):
    product_id: UUID
    rating: int = Field(..., ge=1, le=5, description="Rating from 1 to 5 stars")
    title: str = Field(..., min_length=2, max_length=150)
    comment: str = Field(..., min_length=5)

class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5)
    title: Optional[str] = Field(None, min_length=2, max_length=150)
    comment: Optional[str] = Field(None, min_length=5)

class ReviewResponse(BaseModel):
    id: UUID
    product_id: UUID
    user_id: UUID
    user_name: Optional[str] = None
    rating: int
    title: str
    comment: str
    is_verified_purchase: bool
    is_approved: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
