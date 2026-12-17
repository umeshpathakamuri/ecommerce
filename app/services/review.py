from typing import List, Optional
from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, EntityNotFound, ForbiddenAction
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product
from app.models.review import Review
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewResponse, ReviewUpdate

class ReviewService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_product_reviews(self, product_id: UUID) -> List[ReviewResponse]:
        stmt = (
            select(Review)
            .where(Review.product_id == product_id, Review.is_approved == True)
            .options(selectinload(Review.user))
            .order_by(Review.created_at.desc())
        )
        reviews = list((await self.session.scalars(stmt)).all())
        return [
            ReviewResponse(
                id=r.id,
                product_id=r.product_id,
                user_id=r.user_id,
                user_name=r.user.full_name if r.user else "Anonymous Customer",
                rating=r.rating,
                title=r.title,
                comment=r.comment,
                is_verified_purchase=r.is_verified_purchase,
                is_approved=r.is_approved,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in reviews
        ]

    async def create_review(self, user_id: UUID, data: ReviewCreate) -> Review:
        product = await self.session.get(Product, data.product_id)
        if not product:
            raise EntityNotFound(message="Product not found")

        # Check for existing review by this user on this product
        existing = await self.session.scalar(
            select(Review).where(Review.product_id == data.product_id, Review.user_id == user_id)
        )
        if existing:
            raise ConflictError(message="You have already submitted a review for this product")

        # Verify purchase: Has this user ordered this product and is it DELIVERED?
        purchase_stmt = (
            select(Order)
            .join(OrderItem, OrderItem.order_id == Order.id)
            .where(
                Order.customer_id == user_id,
                OrderItem.product_id == data.product_id,
                Order.order_status == OrderStatus.DELIVERED,
            )
            .limit(1)
        )
        verified_order = await self.session.scalar(purchase_stmt)
        is_verified = verified_order is not None

        review = Review(
            product_id=data.product_id,
            user_id=user_id,
            order_id=verified_order.id if verified_order else None,
            rating=data.rating,
            title=data.title,
            comment=data.comment,
            is_verified_purchase=is_verified,
            is_approved=True,
        )
        self.session.add(review)
        await self.session.flush()

        # Recalculate Product average rating & review count
        stats_stmt = select(
            func.avg(Review.rating),
            func.count(Review.id),
        ).where(Review.product_id == data.product_id, Review.is_approved == True)
        avg_rating, count = (await self.session.execute(stats_stmt)).one()

        product.rating_average = round(float(avg_rating or 0.0), 1)
        product.review_count = int(count or 0)

        await self.session.commit()
        await self.session.refresh(review)
        return review
