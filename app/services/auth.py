from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadCredentials, ConflictError, EntityNotFound
from app.core.security import create_access_token, create_refresh_token, get_password_hash, verify_password
from app.models.user import User, UserRole
from app.models.cart import Cart
from app.models.wishlist import Wishlist
from app.schemas.auth import LoginRequest, RegisterRequest, Token

class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def register(self, data: RegisterRequest) -> Token:
        # Check if user with email already exists
        existing_user = await self.session.scalar(
            select(User).where(User.email == data.email.lower().strip())
        )
        if existing_user:
            raise ConflictError(message="A user with this email address already exists")

        # Create user
        user = User(
            email=data.email.lower().strip(),
            hashed_password=get_password_hash(data.password),
            full_name=data.full_name.strip(),
            phone_number=data.phone_number,
            role=data.role,
            is_active=True,
            is_verified=True,  # Default to active/verified for immediate usability
        )
        self.session.add(user)
        await self.session.flush()

        # Initialize Cart and Wishlist for new customer
        if user.role == UserRole.CUSTOMER:
            cart = Cart(user_id=user.id)
            wishlist = Wishlist(user_id=user.id)
            self.session.add(cart)
            self.session.add(wishlist)

        await self.session.commit()
        await self.session.refresh(user)

        # Generate tokens
        access_token = create_access_token(subject=user.id, role=user.role.value)
        refresh_token = create_refresh_token(subject=user.id, role=user.role.value)

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            role=user.role,
            user_id=user.id,
        )

    async def login(self, data: LoginRequest) -> Token:
        user = await self.session.scalar(
            select(User).where(User.email == data.email.lower().strip())
        )
        if not user:
            raise BadCredentials(message="Invalid email or password")

        if not verify_password(data.password, user.hashed_password):
            raise BadCredentials(message="Invalid email or password")

        if not user.is_active:
            raise BadCredentials(message="Your account has been deactivated. Please contact support.")

        access_token = create_access_token(subject=user.id, role=user.role.value)
        refresh_token = create_refresh_token(subject=user.id, role=user.role.value)

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            role=user.role,
            user_id=user.id,
        )

    async def get_user_by_id(self, user_id: UUID) -> User:
        user = await self.session.get(User, user_id)
        if not user:
            raise EntityNotFound(message="User not found")
        return user
