from typing import List
from uuid import UUID
from fastapi import APIRouter, status
from app.api.dependencies import CurrentUserDep, DbDep
from app.schemas.address import AddressCreate, AddressResponse, AddressUpdate
from app.schemas.auth import ChangePasswordRequest, UserProfile, UserUpdate
from app.services.user import UserService

router = APIRouter(prefix="/users", tags=["Users & Addresses"])

@router.get("/profile", response_model=UserProfile)
async def get_profile(current_user: CurrentUserDep, db: DbDep):
    service = UserService(db)
    return await service.get_profile(current_user.id)

@router.put("/profile", response_model=UserProfile)
async def update_profile(data: UserUpdate, current_user: CurrentUserDep, db: DbDep):
    service = UserService(db)
    return await service.update_profile(current_user.id, data)

@router.post("/change-password", status_code=status.HTTP_200_OK)
async def change_password(data: ChangePasswordRequest, current_user: CurrentUserDep, db: DbDep):
    service = UserService(db)
    await service.change_password(current_user.id, data)
    return {"success": True, "message": "Password changed successfully"}

# Address routes
@router.get("/addresses", response_model=List[AddressResponse])
async def list_addresses(current_user: CurrentUserDep, db: DbDep):
    service = UserService(db)
    return await service.list_addresses(current_user.id)

@router.post("/addresses", response_model=AddressResponse, status_code=status.HTTP_201_CREATED)
async def create_address(data: AddressCreate, current_user: CurrentUserDep, db: DbDep):
    service = UserService(db)
    return await service.create_address(current_user.id, data)

@router.put("/addresses/{address_id}", response_model=AddressResponse)
async def update_address(address_id: UUID, data: AddressUpdate, current_user: CurrentUserDep, db: DbDep):
    service = UserService(db)
    return await service.update_address(current_user.id, address_id, data)

@router.delete("/addresses/{address_id}", status_code=status.HTTP_200_OK)
async def delete_address(address_id: UUID, current_user: CurrentUserDep, db: DbDep):
    service = UserService(db)
    await service.delete_address(current_user.id, address_id)
    return {"success": True, "message": "Address deleted successfully"}
