from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import EntityNotFound
from app.models.product import Product
from app.models.wishlist import Wishlist, WishlistItem
from app.schemas.wishlist import WishlistItemDetail, WishlistResponse

class WishlistService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_wishlist(self, user_id: UUID) -> Wishlist:
        stmt = (
            select(Wishlist)
            .where(Wishlist.user_id == user_id)
            .options(
                selectinload(Wishlist.items).selectinload(WishlistItem.product).selectinload(Product.images)
            )
        )
        wishlist = await self.session.scalar(stmt)
        if not wishlist:
            wishlist = Wishlist(user_id=user_id)
            self.session.add(wishlist)
            await self.session.commit()
            wishlist = await self.session.scalar(stmt)
        return wishlist

    async def get_wishlist_response(self, user_id: UUID) -> WishlistResponse:
        wishlist = await self.get_or_create_wishlist(user_id)
        items: list[WishlistItemDetail] = []
        for item in wishlist.items:
            product = item.product
            if not product or not product.is_active:
                continue
            img_url = product.images[0].image_url if product.images else None
            items.append(
                WishlistItemDetail(
                    id=item.id,
                    product_id=product.id,
                    product_title=product.title,
                    brand=product.brand,
                    base_price=product.base_price,
                    discount_percentage=product.discount_percentage,
                    rating_average=product.rating_average,
                    image_url=img_url,
                    created_at=item.created_at,
                )
            )
        return WishlistResponse(
            id=wishlist.id,
            user_id=wishlist.user_id,
            items=items,
            item_count=len(items),
        )

    async def add_item(self, user_id: UUID, product_id: UUID) -> WishlistResponse:
        wishlist = await self.get_or_create_wishlist(user_id)
        product = await self.session.get(Product, product_id)
        if not product or not product.is_active:
            raise EntityNotFound(message="Product not found or inactive")

        # Check if already in wishlist
        existing = next((i for i in wishlist.items if i.product_id == product_id), None)
        if not existing:
            new_item = WishlistItem(wishlist_id=wishlist.id, product_id=product_id)
            self.session.add(new_item)
            await self.session.commit()

        return await self.get_wishlist_response(user_id)

    async def remove_item(self, user_id: UUID, item_id: UUID) -> WishlistResponse:
        wishlist = await self.get_or_create_wishlist(user_id)
        item = next((i for i in wishlist.items if i.id == item_id or i.product_id == item_id), None)
        if item:
            await self.session.delete(item)
            await self.session.commit()
        return await self.get_wishlist_response(user_id)
