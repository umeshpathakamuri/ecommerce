from typing import List, Optional
from uuid import UUID
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, EntityNotFound, ForbiddenAction
from app.database.redis import redis_client
from app.models.category import Category
from app.models.product import Product, ProductImage, ProductVariant
from app.schemas.product import (
    PaginatedProductsResponse,
    ProductCreate,
    ProductDetailResponse,
    ProductListResponse,
    ProductUpdate,
    ProductVariantCreate,
    ProductVariantUpdate,
)

class ProductService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_products(
        self,
        q: Optional[str] = None,
        category_slug: Optional[str] = None,
        category_id: Optional[UUID] = None,
        brand: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        min_rating: Optional[float] = None,
        is_featured: Optional[bool] = None,
        seller_id: Optional[UUID] = None,
        sort_by: str = "newest",  # newest, price_asc, price_desc, rating
        page: int = 1,
        limit: int = 20,
    ) -> PaginatedProductsResponse:
        cache_key = f"products:search:{q}:{category_slug}:{category_id}:{brand}:{min_price}:{max_price}:{min_rating}:{is_featured}:{seller_id}:{sort_by}:{page}:{limit}"
        cached = await redis_client.get(cache_key)
        if cached:
            return PaginatedProductsResponse(**cached)

        stmt = (
            select(Product)
            .where(Product.is_active == True)
            .options(
                selectinload(Product.variants),
                selectinload(Product.images),
            )
        )

        # Keyword Search across title, brand, and description
        if q:
            search_term = f"%{q.strip()}%"
            stmt = stmt.where(
                or_(
                    Product.title.ilike(search_term),
                    Product.brand.ilike(search_term),
                    Product.description.ilike(search_term),
                )
            )

        # Filter by Category
        if category_id:
            stmt = stmt.where(Product.category_id == category_id)
        elif category_slug:
            cat_stmt = select(Category.id).where(Category.slug == category_slug)
            cat_id = await self.session.scalar(cat_stmt)
            if cat_id:
                stmt = stmt.where(Product.category_id == cat_id)

        # Filter by Brand
        if brand:
            stmt = stmt.where(Product.brand.ilike(f"%{brand.strip()}%"))

        # Filter by Price Range
        if min_price is not None:
            stmt = stmt.where(Product.base_price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.base_price <= max_price)

        # Filter by Minimum Rating
        if min_rating is not None:
            stmt = stmt.where(Product.rating_average >= min_rating)

        # Filter by Featured
        if is_featured is not None:
            stmt = stmt.where(Product.is_featured == is_featured)

        # Filter by Seller
        if seller_id is not None:
            stmt = stmt.where(Product.seller_id == seller_id)

        # Total Count Query
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_items = (await self.session.scalar(count_stmt)) or 0

        # Sorting
        if sort_by == "price_asc":
            stmt = stmt.order_by(Product.base_price.asc())
        elif sort_by == "price_desc":
            stmt = stmt.order_by(Product.base_price.desc())
        elif sort_by == "rating":
            stmt = stmt.order_by(Product.rating_average.desc(), Product.review_count.desc())
        else:  # newest
            stmt = stmt.order_by(Product.created_at.desc())

        # Pagination
        offset = (page - 1) * limit
        stmt = stmt.offset(offset).limit(limit)

        result = await self.session.scalars(stmt)
        products = list(result.all())

        items = [ProductListResponse.model_validate(p) for p in products]
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 1

        response = PaginatedProductsResponse(
            total=total_items,
            page=page,
            limit=limit,
            total_pages=total_pages,
            items=items,
        )

        await redis_client.set(cache_key, response.model_dump(), expire_seconds=120)
        return response

    async def get_by_id(self, product_id: UUID) -> Product:
        stmt = (
            select(Product)
            .where(Product.id == product_id)
            .options(
                selectinload(Product.variants),
                selectinload(Product.images),
            )
        )
        product = await self.session.scalar(stmt)
        if not product:
            raise EntityNotFound(message="Product not found")
        return product

    async def get_by_slug(self, slug: str) -> Product:
        stmt = (
            select(Product)
            .where(Product.slug == slug)
            .options(
                selectinload(Product.variants),
                selectinload(Product.images),
            )
        )
        product = await self.session.scalar(stmt)
        if not product:
            raise EntityNotFound(message="Product not found")
        return product

    async def create(self, seller_id: UUID, data: ProductCreate) -> Product:
        existing = await self.session.scalar(select(Product).where(Product.slug == data.slug))
        if existing:
            raise ConflictError(message="A product with this slug already exists")

        product = Product(
            title=data.title,
            slug=data.slug.strip().lower(),
            description=data.description,
            brand=data.brand,
            base_price=data.base_price,
            discount_percentage=data.discount_percentage,
            category_id=data.category_id,
            seller_id=seller_id,
            is_active=data.is_active,
            is_featured=data.is_featured,
        )
        self.session.add(product)
        await self.session.flush()

        # Add variants
        if data.variants:
            for v_data in data.variants:
                variant = ProductVariant(
                    product_id=product.id,
                    sku=v_data.sku,
                    title=v_data.title,
                    price=v_data.price,
                    compare_at_price=v_data.compare_at_price,
                    stock_quantity=v_data.stock_quantity,
                    attributes=v_data.attributes,
                    is_active=v_data.is_active,
                )
                self.session.add(variant)
        else:
            # Create a default variant if none specified
            default_variant = ProductVariant(
                product_id=product.id,
                sku=f"{product.slug}-DEFAULT",
                title="Standard",
                price=product.base_price,
                stock_quantity=10,
                attributes={"type": "standard"},
            )
            self.session.add(default_variant)

        # Add images
        for idx, img_data in enumerate(data.images):
            image = ProductImage(
                product_id=product.id,
                image_url=img_data.image_url,
                alt_text=img_data.alt_text or product.title,
                is_primary=(idx == 0 or img_data.is_primary),
                display_order=img_data.display_order or idx,
            )
            self.session.add(image)

        await self.session.commit()
        await redis_client.delete_pattern("products:search:*")
        return await self.get_by_id(product.id)

    async def update(self, seller_id: UUID, product_id: UUID, data: ProductUpdate, is_admin: bool = False) -> Product:
        product = await self.get_by_id(product_id)
        if not is_admin and product.seller_id != seller_id:
            raise ForbiddenAction(message="You can only update your own products")

        for field, val in data.model_dump(exclude_unset=True).items():
            setattr(product, field, val)

        await self.session.commit()
        await redis_client.delete_pattern("products:search:*")
        return await self.get_by_id(product.id)

    async def delete(self, seller_id: UUID, product_id: UUID, is_admin: bool = False) -> None:
        product = await self.get_by_id(product_id)
        if not is_admin and product.seller_id != seller_id:
            raise ForbiddenAction(message="You can only delete your own products")
        product.is_active = False
        await self.session.commit()
        await redis_client.delete_pattern("products:search:*")
