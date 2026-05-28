import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class User(UUIDMixin, TimestampMixin, Base):
    """Bảng users — lưu thông tin tài khoản và audit.

    Thiết kế chủ động:
    - is_active: soft-disable / vô hiệu hoá mà không mất dữ liệu
    - role_id: FK tới bảng roles — phân quyền linh hoạt, dễ mở rộng
    - last_login_at / last_login_ip: phục vụ security audit, phát hiện anomaly
    """
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="RESTRICT"),
        nullable=False,
    )

    # Audit fields — cập nhật mỗi lần login thành công
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_login_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)  # IPv6 max = 45 chars

    # Relationships
    role: Mapped["Role"] = relationship(
        back_populates="users",
        lazy="joined",  # luôn load cùng user để check quyền không cần query thêm
    )
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email}>"


# Import ở đây để tránh circular import với token model và role model
from app.models.token import RefreshToken  # noqa: E402, F401
from app.models.role import Role  # noqa: E402, F401
