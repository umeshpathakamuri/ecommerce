from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Query, status
from app.api.dependencies import DbDep, SellerDep
from app.schemas.product import (
    PaginatedProductsResponse,
    ProductCreate,
    ProductDetailResponse,
    ProductUpdate,
)
from app.services.product import ProductService

router = APIRouter(prefix="/products", tags=["Products & Catalog"])

@router.get("", response_model=PaginatedProductsResponse)
async def list_products(
    db: DbDep,
    q: Optional[str] = Query(None, description="Full-text search keyword across title, brand, description"),
    category_slug: Optional[str] = Query(None, description="Filter by category slug"),
    category_id: Optional[UUID] = Query(None, description="Filter by category ID"),
    brand: Optional[str] = Query(None, description="Filter by brand name"),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price filter"),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price filter"),
    min_rating: Optional[float] = Query(None, ge=0, le=5, description="Minimum customer star rating"),
    is_featured: Optional[bool] = Query(None, description="Filter featured products for home hero showcase"),
    sort_by: str = Query("newest", pattern="^(newest|price_asc|price_desc|rating)$", description="Sort order"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Search and filter products catalog with multi-faceted filtering, sorting, and pagination.
    Backed by PostgreSQL and high-performance Redis query caching.
    """
    service = ProductService(db)
    return await service.list_products(
        q=q,
        category_slug=category_slug,
        category_id=category_id,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        min_rating=min_rating,
        is_featured=is_featured,
        sort_by=sort_by,
        page=page,
        limit=limit,
    )

@router.get("/{id_or_slug}", response_model=ProductDetailResponse)
async def get_product(id_or_slug: str, db: DbDep):
    """Retrieve full product details including image gallery and available variants."""
    service = ProductService(db)
    try:
        product_id = UUID(id_or_slug)
        return await service.get_by_id(product_id)
    except ValueError:
        return await service.get_by_slug(id_or_slug)

@router.post("", response_model=ProductDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_product(data: ProductCreate, seller: SellerDep, db: DbDep):
    """Seller/Admin: Add a new product with variants and images to the catalog."""
    service = ProductService(db)
    return await service.create(seller_id=seller.id, data=data)

@router.put("/{product_id}", response_model=ProductDetailResponse)
async def update_product(product_id: UUID, data: ProductUpdate, seller: SellerDep, db: DbDep):
    """Seller/Admin: Update product information."""
    service = ProductService(db)
    is_admin = (seller.role.value == "ADMIN")
    return await service.update(seller_id=seller.id, product_id=product_id, data=data, is_admin=is_admin)

@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
async def delete_product(product_id: UUID, seller: SellerDep, db: DbDep):
    """Seller/Admin: Deactivate a product."""
    service = ProductService(db)
    is_admin = (seller.role.value == "ADMIN")
    await service.delete(seller_id=seller.id, product_id=product_id, is_admin=is_admin)
    return {"success": True, "message": "Product deactivated successfully"}
