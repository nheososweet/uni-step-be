from pydantic import EmailStr, Field

from app.schemas.base import AppBaseModel
from app.schemas.user import UserRead


class LoginRequest(AppBaseModel):
    email: EmailStr
    password: str


class RegisterRequest(AppBaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)
    full_name: str | None = Field(default=None, max_length=255)


class TokenResponse(AppBaseModel):
    """Response sau login / refresh thành công."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserRead


class RefreshRequest(AppBaseModel):
    refresh_token: str


class AccessTokenResponse(AppBaseModel):
    """Response sau refresh — chỉ trả access_token mới + refresh_token đã rotate."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
