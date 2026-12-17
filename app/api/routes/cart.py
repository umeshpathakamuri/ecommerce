from uuid import UUID
from fastapi import APIRouter, status
from app.api.dependencies import CurrentUserDep, DbDep
from app.schemas.cart import AddToCartRequest, CartResponse, UpdateCartItemRequest
from app.services.cart import CartService

router = APIRouter(prefix="/cart", tags=["Shopping Cart"])

@router.get("", response_model=CartResponse)
async def get_cart(current_user: CurrentUserDep, db: DbDep):
    """Retrieve current customer's shopping cart with real-time recalculated totals."""
    service = CartService(db)
    return await service.get_cart_response(current_user.id)

@router.post("/items", response_model=CartResponse, status_code=status.HTTP_200_OK)
async def add_item_to_cart(data: AddToCartRequest, current_user: CurrentUserDep, db: DbDep):
    """Add a product variant and quantity to the cart."""
    service = CartService(db)
    return await service.add_item(current_user.id, data)

@router.patch("/items/{item_id}", response_model=CartResponse)
async def update_cart_item(item_id: UUID, data: UpdateCartItemRequest, current_user: CurrentUserDep, db: DbDep):
    """Update quantity of an item in the cart."""
    service = CartService(db)
    return await service.update_item_quantity(current_user.id, item_id, data)

@router.delete("/items/{item_id}", response_model=CartResponse)
async def remove_cart_item(item_id: UUID, current_user: CurrentUserDep, db: DbDep):
    """Remove an item completely from the cart."""
    service = CartService(db)
    return await service.remove_item(current_user.id, item_id)

@router.delete("/clear", status_code=status.HTTP_200_OK)
async def clear_cart(current_user: CurrentUserDep, db: DbDep):
    """Empty all items from the shopping cart."""
    service = CartService(db)
    await service.clear_cart(current_user.id)
    return {"success": True, "message": "Cart cleared successfully"}
