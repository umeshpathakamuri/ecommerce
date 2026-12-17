from typing import List
from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.api.dependencies import DbDep, SellerDep
from app.models.order import Order, OrderItem
from app.models.product import Product
from app.schemas.admin import SellerDashboardStats
from app.schemas.order import OrderResponse
from app.schemas.product import ProductListResponse
from app.services.admin import AdminService

router = APIRouter(prefix="/seller", tags=["Seller Dashboard"])

@router.get("/stats", response_model=SellerDashboardStats)
async def get_seller_dashboard_stats(seller: SellerDep, db: DbDep):
    """Retrieve seller store metrics: product count, total sales revenue, low stock alerts."""
    service = AdminService(db)
    return await service.get_seller_stats(seller.id)

@router.get("/my-products", response_model=List[ProductListResponse])
async def list_my_products(seller: SellerDep, db: DbDep):
    """List all products owned by the authenticated seller."""
    stmt = (
        select(Product)
        .where(Product.seller_id == seller.id)
        .options(selectinload(Product.variants), selectinload(Product.images))
        .order_by(Product.created_at.desc())
    )
    result = await db.scalars(stmt)
    products = list(result.all())
    return [ProductListResponse.model_validate(p) for p in products]

@router.get("/my-orders", response_model=List[OrderResponse])
async def list_my_orders(seller: SellerDep, db: DbDep):
    """List orders that contain products sold by the authenticated seller."""
    stmt = (
        select(Order)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .join(Product, Product.id == OrderItem.product_id)
        .where(Product.seller_id == seller.id)
        .distinct()
        .options(selectinload(Order.items), selectinload(Order.events))
        .order_by(Order.created_at.desc())
    )
    result = await db.scalars(stmt)
    return list(result.all())
