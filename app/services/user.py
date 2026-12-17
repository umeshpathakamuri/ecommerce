from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import EntityNotFound, ForbiddenAction
from app.core.security import get_password_hash, verify_password
from app.models.user import Address, User
from app.schemas.address import AddressCreate, AddressUpdate
from app.schemas.auth import ChangePasswordRequest, UserUpdate

class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_profile(self, user_id: UUID) -> User:
        user = await self.session.get(User, user_id)
        if not user:
            raise EntityNotFound(message="User not found")
        return user

    async def update_profile(self, user_id: UUID, data: UserUpdate) -> User:
        user = await self.get_profile(user_id)
        if data.full_name is not None:
            user.full_name = data.full_name.strip()
        if data.phone_number is not None:
            user.phone_number = data.phone_number
        if data.avatar_url is not None:
            user.avatar_url = data.avatar_url
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def change_password(self, user_id: UUID, data: ChangePasswordRequest) -> None:
        user = await self.get_profile(user_id)
        if not verify_password(data.current_password, user.hashed_password):
            raise ForbiddenAction(message="Current password does not match")
        user.hashed_password = get_password_hash(data.new_password)
        await self.session.commit()

    # Address Management
    async def list_addresses(self, user_id: UUID) -> List[Address]:
        stmt = select(Address).where(Address.user_id == user_id).order_by(Address.is_default.desc(), Address.created_at.desc())
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def create_address(self, user_id: UUID, data: AddressCreate) -> Address:
        # If this is the user's first address, make it default automatically
        existing_count = await self.session.scalar(
            select(Address).where(Address.user_id == user_id)
        )
        should_be_default = data.is_default or (existing_count is None)

        if should_be_default:
            # Unset any existing default address
            await self.session.execute(
                update(Address).where(Address.user_id == user_id).values(is_default=False)
            )

        address = Address(
            user_id=user_id,
            full_name=data.full_name,
            phone_number=data.phone_number,
            address_line1=data.address_line1,
            address_line2=data.address_line2,
            city=data.city,
            state=data.state,
            postal_code=data.postal_code,
            country=data.country,
            is_default=should_be_default,
        )
        self.session.add(address)
        await self.session.commit()
        await self.session.refresh(address)
        return address

    async def update_address(self, user_id: UUID, address_id: UUID, data: AddressUpdate) -> Address:
        address = await self.session.get(Address, address_id)
        if not address or address.user_id != user_id:
            raise EntityNotFound(message="Address not found")

        if data.is_default:
            await self.session.execute(
                update(Address).where(Address.user_id == user_id).values(is_default=False)
            )
            address.is_default = True

        for field, value in data.model_dump(exclude_unset=True).items():
            if field != "is_default":
                setattr(address, field, value)

        await self.session.commit()
        await self.session.refresh(address)
        return address

    async def delete_address(self, user_id: UUID, address_id: UUID) -> None:
        address = await self.session.get(Address, address_id)
        if not address or address.user_id != user_id:
            raise EntityNotFound(message="Address not found")
        await self.session.delete(address)
        await self.session.commit()
