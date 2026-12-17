from typing import List
from uuid import UUID
from fastapi import APIRouter, status
from app.api.dependencies import CurrentUserDep, DbDep
from app.schemas.review import ReviewCreate, ReviewResponse
from app.services.review import ReviewService

router = APIRouter(prefix="/reviews", tags=["Reviews & Ratings"])

@router.get("/product/{product_id}", response_model=List[ReviewResponse])
async def list_product_reviews(product_id: UUID, db: DbDep):
    """Retrieve all approved reviews and ratings for a given product."""
    service = ReviewService(db)
    return await service.list_product_reviews(product_id)

@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def submit_review(data: ReviewCreate, current_user: CurrentUserDep, db: DbDep):
    """
    Submit customer review with rating (1-5 stars).
    Automatically validates verified purchase status and recalculates product average rating.
    """
    service = ReviewService(db)
    review = await service.create_review(current_user.id, data)
    return ReviewResponse(
        id=review.id,
        product_id=review.product_id,
        user_id=review.user_id,
        user_name=current_user.full_name,
        rating=review.rating,
        title=review.title,
        comment=review.comment,
        is_verified_purchase=review.is_verified_purchase,
        is_approved=review.is_approved,
        created_at=review.created_at,
        updated_at=review.updated_at,
    )
