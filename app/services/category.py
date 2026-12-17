from typing import List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, EntityNotFound
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate

class CategoryService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(self, active_only: bool = True) -> List[Category]:
        stmt = (
            select(Category)
            .where(Category.parent_id == None)  # Fetch root categories first
            .options(selectinload(Category.subcategories))
            .order_by(Category.name.asc())
        )
        if active_only:
            stmt = stmt.where(Category.is_active == True)
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def get_by_id(self, category_id: UUID) -> Category:
        category = await self.session.get(
            Category, category_id, options=[selectinload(Category.subcategories)]
        )
        if not category:
            raise EntityNotFound(message="Category not found")
        return category

    async def get_by_slug(self, slug: str) -> Category:
        stmt = select(Category).where(Category.slug == slug).options(selectinload(Category.subcategories))
        category = await self.session.scalar(stmt)
        if not category:
            raise EntityNotFound(message="Category not found")
        return category

    async def create(self, data: CategoryCreate) -> Category:
        # Check uniqueness of slug
        existing = await self.session.scalar(select(Category).where(Category.slug == data.slug))
        if existing:
            raise ConflictError(message="A category with this slug already exists")

        category = Category(
            name=data.name.strip(),
            slug=data.slug.strip().lower(),
            description=data.description,
            image_url=data.image_url,
            parent_id=data.parent_id,
            is_active=data.is_active,
        )
        self.session.add(category)
        await self.session.commit()
        await self.session.refresh(category)
        return category

    async def update(self, category_id: UUID, data: CategoryUpdate) -> Category:
        category = await self.get_by_id(category_id)
        for field, val in data.model_dump(exclude_unset=True).items():
            setattr(category, field, val)
        await self.session.commit()
        await self.session.refresh(category)
        return category

    async def delete(self, category_id: UUID) -> None:
        category = await self.get_by_id(category_id)
        category.is_active = False  # Soft deactivate to avoid breaking product relations
        await self.session.commit()
