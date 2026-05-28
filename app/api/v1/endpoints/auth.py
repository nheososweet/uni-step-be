from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.schemas.auth import (
    AccessTokenResponse,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.user import ChangePasswordRequest
from app.services.auth import AuthService
from app.services.user import UserService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/token",
    response_model=TokenResponse,
    include_in_schema=False,  # ẩn khỏi docs, chỉ dùng nội bộ cho Swagger Authorize
)
async def swagger_login(
    form: OAuth2PasswordRequestForm = Depends(),
    request: Request = None,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Endpoint OAuth2 chuẩn cho nút Authorize trên Swagger UI.

    Swagger gửi form-data với field `username` (= email) + `password`.
    Endpoint này map sang LoginRequest rồi gọi cùng AuthService.login().
    """
    return await AuthService(db).login(
        LoginRequest(email=form.username, password=form.password),
        request,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Đăng ký tài khoản mới. Trả về access + refresh token ngay sau khi tạo."""
    return await AuthService(db).register(data)


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Đăng nhập. Ghi lại last_login_at và last_login_ip."""
    return await AuthService(db).login(data, request)


@router.post("/refresh", response_model=AccessTokenResponse)
async def refresh_token(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> AccessTokenResponse:
    """Đổi refresh token lấy access token mới (token rotation).

    Refresh token cũ bị vô hiệu hoá sau khi gọi endpoint này.
    """
    return await AuthService(db).refresh(data.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Thu hồi refresh token. Access token hết hạn tự nhiên sau 30 phút."""
    await AuthService(db).logout(data.refresh_token)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: ChangePasswordRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Đổi mật khẩu. Yêu cầu xác thực mật khẩu hiện tại."""
    await UserService(db).change_password(current_user, data)
