from typing import List
from uuid import UUID
from fastapi import APIRouter, status
from app.api.dependencies import AdminDep, DbDep
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate
from app.services.category import CategoryService

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.get("", response_model=List[CategoryResponse])
async def list_categories(db: DbDep):
    """Retrieve full hierarchical category tree."""
    service = CategoryService(db)
    return await service.list_all()

@router.get("/{slug}", response_model=CategoryResponse)
async def get_category_by_slug(slug: str, db: DbDep):
    service = CategoryService(db)
    return await service.get_by_slug(slug)

@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(data: CategoryCreate, admin: AdminDep, db: DbDep):
    """Admin-only: Create a new root or nested category."""
    service = CategoryService(db)
    return await service.create(data)

@router.put("/{category_id}", response_model=CategoryResponse)
async def update_category(category_id: UUID, data: CategoryUpdate, admin: AdminDep, db: DbDep):
    """Admin-only: Update category details."""
    service = CategoryService(db)
    return await service.update(category_id, data)

@router.delete("/{category_id}", status_code=status.HTTP_200_OK)
async def delete_category(category_id: UUID, admin: AdminDep, db: DbDep):
    """Admin-only: Deactivate a category."""
    service = CategoryService(db)
    await service.delete(category_id)
    return {"success": True, "message": "Category deactivated successfully"}
