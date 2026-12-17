from fastapi import APIRouter, Query, status
from app.api.dependencies import AdminDep, CurrentUserDep, DbDep
from app.schemas.coupon import ApplyCouponRequest, CouponCreate, CouponResponse, CouponValidateResponse
from app.services.coupon import CouponService

router = APIRouter(prefix="/coupons", tags=["Coupons"])

@router.post("/validate", response_model=CouponValidateResponse)
async def validate_coupon(
    data: ApplyCouponRequest,
    current_user: CurrentUserDep,
    db: DbDep,
    subtotal: float = Query(..., ge=0, description="Current cart subtotal to calculate discount against"),
):
    """Validate a coupon code against minimum order, expiration, and usage limits."""
    service = CouponService(db)
    return await service.validate_coupon(data.code, current_user.id, subtotal)

@router.post("", response_model=CouponResponse, status_code=status.HTTP_201_CREATED)
async def create_coupon(data: CouponCreate, admin: AdminDep, db: DbDep):
    """Admin-only: Create a new promotional discount coupon."""
    service = CouponService(db)
    return await service.create_coupon(data)
