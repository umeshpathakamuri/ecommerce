from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, EntityNotFound, InvalidCoupon
from app.models.coupon import Coupon, CouponUsage, DiscountType
from app.schemas.coupon import CouponCreate, CouponResponse, CouponUpdate, CouponValidateResponse

class CouponService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_code(self, code: str) -> Coupon:
        coupon = await self.session.scalar(
            select(Coupon).where(Coupon.code == code.strip().upper())
        )
        if not coupon:
            raise EntityNotFound(message=f"Coupon code '{code}' does not exist")
        return coupon

    async def validate_coupon(self, code: str, user_id: UUID, order_subtotal: float) -> CouponValidateResponse:
        try:
            coupon = await self.get_by_code(code)
        except EntityNotFound:
            return CouponValidateResponse(
                valid=False,
                code=code,
                discount_type=DiscountType.PERCENTAGE,
                discount_value=0.0,
                calculated_discount=0.0,
                message="Coupon code not found",
            )

        now = datetime.now(timezone.utc)

        if not coupon.is_active:
            return CouponValidateResponse(
                valid=False,
                code=coupon.code,
                discount_type=coupon.discount_type,
                discount_value=coupon.discount_value,
                calculated_discount=0.0,
                message="This coupon is no longer active",
            )

        if coupon.valid_from > now or coupon.valid_until < now:
            return CouponValidateResponse(
                valid=False,
                code=coupon.code,
                discount_type=coupon.discount_type,
                discount_value=coupon.discount_value,
                calculated_discount=0.0,
                message="This coupon has expired or is not yet valid",
            )

        if coupon.usage_limit is not None and coupon.times_used >= coupon.usage_limit:
            return CouponValidateResponse(
                valid=False,
                code=coupon.code,
                discount_type=coupon.discount_type,
                discount_value=coupon.discount_value,
                calculated_discount=0.0,
                message="Coupon usage limit has been reached",
            )

        if order_subtotal < coupon.min_order_amount:
            return CouponValidateResponse(
                valid=False,
                code=coupon.code,
                discount_type=coupon.discount_type,
                discount_value=coupon.discount_value,
                calculated_discount=0.0,
                message=f"Minimum order amount of ${coupon.min_order_amount:.2f} required to use this coupon",
            )

        # Check if user already used this coupon
        already_used = await self.session.scalar(
            select(CouponUsage).where(CouponUsage.coupon_id == coupon.id, CouponUsage.user_id == user_id)
        )
        if already_used:
            return CouponValidateResponse(
                valid=False,
                code=coupon.code,
                discount_type=coupon.discount_type,
                discount_value=coupon.discount_value,
                calculated_discount=0.0,
                message="You have already applied this coupon to a previous order",
            )

        # Calculate discount
        if coupon.discount_type == DiscountType.PERCENTAGE:
            discount = round(order_subtotal * (coupon.discount_value / 100.0), 2)
            if coupon.max_discount_amount:
                discount = min(discount, coupon.max_discount_amount)
        else:
            discount = min(coupon.discount_value, order_subtotal)

        return CouponValidateResponse(
            valid=True,
            code=coupon.code,
            discount_type=coupon.discount_type,
            discount_value=coupon.discount_value,
            calculated_discount=round(discount, 2),
            message="Coupon applied successfully",
        )

    async def create_coupon(self, data: CouponCreate) -> Coupon:
        existing = await self.session.scalar(
            select(Coupon).where(Coupon.code == data.code.strip().upper())
        )
        if existing:
            raise ConflictError(message="A coupon with this code already exists")

        coupon = Coupon(
            code=data.code.strip().upper(),
            discount_type=data.discount_type,
            discount_value=data.discount_value,
            min_order_amount=data.min_order_amount,
            max_discount_amount=data.max_discount_amount,
            usage_limit=data.usage_limit,
            valid_from=data.valid_from,
            valid_until=data.valid_until,
            is_active=data.is_active,
        )
        self.session.add(coupon)
        await self.session.commit()
        await self.session.refresh(coupon)
        return coupon
