import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import AdminUser, CurrentUser
from app.schemas.base import PaginatedResponse
from app.schemas.user import UserAdminUpdate, UserRead, UserUpdate
from app.services.user import UserService

router = APIRouter(prefix="/users", tags=["users"])


# ---------------------------------------------------------------------------
# Endpoints cho user hiện tại (/me)
# ---------------------------------------------------------------------------

@router.get("/me", response_model=UserRead)
async def get_my_profile(current_user: CurrentUser) -> UserRead:
    """Lấy thông tin profile của user đang đăng nhập."""
    return UserRead.model_validate(current_user)


@router.patch("/me", response_model=UserRead)
async def update_my_profile(
    data: UserUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """Cập nhật profile (full_name)."""
    user = await UserService(db).update_profile(current_user, data)
    return UserRead.model_validate(user)


# ---------------------------------------------------------------------------
# Admin endpoints — yêu cầu role ADMIN
# ---------------------------------------------------------------------------

@router.get("/", response_model=PaginatedResponse[UserRead])
async def list_users(
    _: AdminUser,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1, description="Số trang, bắt đầu từ 1"),
    page_size: int = Query(default=20, ge=1, le=100, description="Số bản ghi mỗi trang"),
    search: str | None = Query(default=None, description="Tìm theo tên (full_name)"),
) -> PaginatedResponse[UserRead]:
    """[Admin] Danh sách users với phân trang và tìm kiếm theo tên."""
    import math
    users, total = await UserService(db).list_users(page=page, page_size=page_size, search=search)
    return PaginatedResponse(
        items=[UserRead.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: uuid.UUID,
    _: AdminUser,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """[Admin] Xem thông tin một user."""
    user = await UserService(db).get_by_id(user_id)
    return UserRead.model_validate(user)


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: uuid.UUID,
    data: UserAdminUpdate,
    _: AdminUser,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """[Admin] Cập nhật thông tin user (bao gồm role, is_active)."""
    user = await UserService(db).admin_update(user_id, data)
    return UserRead.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: uuid.UUID,
    _: AdminUser,
    db: AsyncSession = Depends(get_db),
) -> None:
    """[Admin] Xoá user vĩnh viễn."""
    await UserService(db).delete(user_id)
