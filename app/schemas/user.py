import uuid
from datetime import datetime

from pydantic import EmailStr, Field, field_validator

from app.schemas.base import AppBaseModel


class RoleRead(AppBaseModel):
    """Schema role trả về kèm user — chỉ expose thông tin cần thiết."""
    id: uuid.UUID
    name: str
    key: str


class UserCreate(AppBaseModel):
    """Schema dùng cho endpoint đăng ký."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)
    full_name: str | None = Field(default=None, max_length=255)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserRead(AppBaseModel):
    """Schema trả về cho client — không bao giờ expose hashed_password."""
    id: uuid.UUID
    email: str
    full_name: str | None
    is_active: bool
    role: RoleRead
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime


class UserUpdate(AppBaseModel):
    """Schema cho PATCH — tất cả field đều optional."""
    full_name: str | None = Field(default=None, max_length=255)


class UserAdminUpdate(AppBaseModel):
    """Schema cho admin update — cho phép thay đổi role và trạng thái."""
    full_name: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None
    role_key: str | None = None  # key của role muốn gán, ví dụ: "admin", "member"


class ChangePasswordRequest(AppBaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=100)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v
