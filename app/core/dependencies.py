from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.exceptions.base import ForbiddenError, UnauthorizedError

# tokenUrl trỏ tới /token — endpoint nhận form username+password chuẩn OAuth2.
# Swagger Authorize sẽ gọi endpoint đó, lấy token, rồi tự gắn Bearer vào mọi request.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


async def get_current_user_id(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> UUID:
    """Decode JWT và trả về user_id. Raise 401 nếu token invalid."""
    try:
        user_id_str = decode_access_token(token)
        return UUID(user_id_str)
    except (JWTError, ValueError):
        raise UnauthorizedError("Could not validate credentials")


async def get_current_user(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Trả về User object từ DB. Import lazily để tránh circular import."""
    from app.repositories.user import UserRepository

    repo = UserRepository(db)
    user = await repo.get(user_id)
    if user is None:
        raise UnauthorizedError("User not found")
    return user


async def get_current_active_user(
    current_user=Depends(get_current_user),
):
    """Kiểm tra tài khoản không bị vô hiệu hoá."""
    if not current_user.is_active:
        raise UnauthorizedError("Account is disabled")
    return current_user


def require_role(role_key: str):
    """Factory tạo dependency check role theo key.

    Dùng cho bất kỳ role nào:
        SomeUser = Annotated[object, Depends(require_role("some_role"))]
    """
    async def _check_role(current_user=Depends(get_current_active_user)):
        if current_user.role.key != role_key:
            raise ForbiddenError(f"Role '{role_key}' required")
        return current_user
    return _check_role


async def require_admin(
    current_user=Depends(get_current_active_user),
):
    """Yêu cầu role admin. Dùng làm dependency cho các endpoint admin-only."""
    if current_user.role.key != "admin":
        raise ForbiddenError("Admin access required")
    return current_user


# Annotated aliases — giúp code endpoint gọn hơn
CurrentUser = Annotated[object, Depends(get_current_active_user)]
AdminUser = Annotated[object, Depends(require_admin)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
