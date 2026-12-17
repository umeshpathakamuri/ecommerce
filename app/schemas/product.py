from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

# Image Schemas
class ProductImageBase(BaseModel):
    image_url: str
    alt_text: Optional[str] = None
    is_primary: bool = False
    display_order: int = 0
    variant_id: Optional[UUID] = None

class ProductImageCreate(ProductImageBase):
    pass

class ProductImageResponse(ProductImageBase):
    id: UUID
    product_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True

# Variant Schemas
class ProductVariantBase(BaseModel):
    sku: str
    title: str
    price: float = Field(..., gt=0)
    compare_at_price: Optional[float] = None
    stock_quantity: int = Field(default=0, ge=0)
    attributes: Dict[str, Any] = {}
    is_active: bool = True

class ProductVariantCreate(ProductVariantBase):
    pass

class ProductVariantUpdate(BaseModel):
    sku: Optional[str] = None
    title: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    compare_at_price: Optional[float] = None
    stock_quantity: Optional[int] = Field(None, ge=0)
    attributes: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None

class ProductVariantResponse(ProductVariantBase):
    id: UUID
    product_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Product Schemas
class ProductBase(BaseModel):
    title: str = Field(..., min_length=2)
    slug: str = Field(..., min_length=2)
    description: str
    brand: str
    base_price: float = Field(..., gt=0)
    discount_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    category_id: UUID
    is_active: bool = True
    is_featured: bool = False

class ProductCreate(ProductBase):
    variants: List[ProductVariantCreate] = []
    images: List[ProductImageCreate] = []

class ProductUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    brand: Optional[str] = None
    base_price: Optional[float] = Field(None, gt=0)
    discount_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    category_id: Optional[UUID] = None
    is_active: Optional[bool] = None
    is_featured: Optional[bool] = None

class ProductListResponse(BaseModel):
    id: UUID
    title: str
    slug: str
    description: str
    brand: str
    base_price: float
    discount_percentage: float
    rating_average: float
    review_count: int
    is_active: bool
    is_featured: bool
    category_id: UUID
    seller_id: UUID
    created_at: datetime
    images: List[ProductImageResponse] = []
    variants: List[ProductVariantResponse] = []

    class Config:
        from_attributes = True

class ProductDetailResponse(ProductListResponse):
    pass

class PaginatedProductsResponse(BaseModel):
    total: int
    page: int
    limit: int
    total_pages: int
    items: List[ProductListResponse]
