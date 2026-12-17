from typing import List
from fastapi import APIRouter
from sqlalchemy import select
from app.api.dependencies import AdminDep, DbDep
from app.models.order import Order
from app.models.user import User
from app.schemas.admin import AdminDashboardStats
from app.schemas.auth import UserProfile
from app.schemas.order import OrderResponse
from app.services.admin import AdminService

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])

@router.get("/stats", response_model=AdminDashboardStats)
async def get_admin_dashboard_stats(admin: AdminDep, db: DbDep):
    """Retrieve platform-wide operational and financial analytics."""
    service = AdminService(db)
    return await service.get_admin_stats()

@router.get("/users", response_model=List[UserProfile])
async def list_users(admin: AdminDep, db: DbDep):
    """List registered users across customer, seller, and administrator roles."""
    result = await db.scalars(select(User).order_by(User.created_at.desc()).limit(100))
    return list(result.all())

@router.get("/orders", response_model=List[OrderResponse])
async def list_all_orders(admin: AdminDep, db: DbDep):
    """List recent orders across the entire platform."""
    result = await db.scalars(select(Order).order_by(Order.created_at.desc()).limit(50))
    return list(result.all())
