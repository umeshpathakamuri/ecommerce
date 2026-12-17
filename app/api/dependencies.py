from typing import Annotated, List, Optional
from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadCredentials, ForbiddenAction, InvalidToken
from app.core.security import decode_token
from app.database.session import get_db
from app.models.user import User, UserRole

security_scheme = HTTPBearer(auto_error=False)

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not credentials:
        raise InvalidToken(message="Missing authentication token")

    token = credentials.credentials
    payload = decode_token(token)
    if not payload:
        raise InvalidToken(message="Token is invalid or has expired")

    user_id_str = payload.get("sub")
    if not user_id_str:
        raise InvalidToken(message="Malformed token payload")

    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise InvalidToken(message="Invalid user identifier in token")

    user = await db.get(User, user_id)
    if not user:
        raise BadCredentials(message="User associated with this token does not exist")

    if not user.is_active:
        raise ForbiddenAction(message="User account is deactivated")

    return user

async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    if not credentials:
        return None
    try:
        return await get_current_user(credentials, db)
    except Exception:
        return None

class RoleChecker:
    def __init__(self, allowed_roles: List[UserRole]):
        self.allowed_roles = allowed_roles

    def __call__(self, user: User = Depends(get_current_user)) -> User:
        if user.role not in self.allowed_roles:
            raise ForbiddenAction(
                message=f"Access denied: Required role {[r.value for r in self.allowed_roles]}, but user has {user.role.value}"
            )
        return user

# Convenient Dependency Type Hints
CurrentUserDep = Annotated[User, Depends(get_current_user)]
OptionalUserDep = Annotated[Optional[User], Depends(get_optional_current_user)]
CustomerDep = Annotated[User, Depends(RoleChecker([UserRole.CUSTOMER, UserRole.ADMIN]))]
SellerDep = Annotated[User, Depends(RoleChecker([UserRole.SELLER, UserRole.ADMIN]))]
AdminDep = Annotated[User, Depends(RoleChecker([UserRole.ADMIN]))]
DbDep = Annotated[AsyncSession, Depends(get_db)]
