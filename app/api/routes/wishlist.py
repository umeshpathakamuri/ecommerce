from uuid import UUID
from fastapi import APIRouter, status
from app.api.dependencies import CurrentUserDep, DbDep
from app.schemas.wishlist import AddToWishlistRequest, WishlistResponse
from app.services.wishlist import WishlistService

router = APIRouter(prefix="/wishlist", tags=["Wishlist"])

@router.get("", response_model=WishlistResponse)
async def get_wishlist(current_user: CurrentUserDep, db: DbDep):
    """Retrieve saved items in customer's wishlist."""
    service = WishlistService(db)
    return await service.get_wishlist_response(current_user.id)

@router.post("/items", response_model=WishlistResponse, status_code=status.HTTP_200_OK)
async def add_to_wishlist(data: AddToWishlistRequest, current_user: CurrentUserDep, db: DbDep):
    """Add a product to the customer's wishlist."""
    service = WishlistService(db)
    return await service.add_item(current_user.id, data.product_id)

@router.delete("/items/{product_id}", response_model=WishlistResponse)
async def remove_from_wishlist(product_id: UUID, current_user: CurrentUserDep, db: DbDep):
    """Remove a product from the wishlist."""
    service = WishlistService(db)
    return await service.remove_item(current_user.id, product_id)
