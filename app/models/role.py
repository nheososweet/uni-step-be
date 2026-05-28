import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class Role(UUIDMixin, TimestampMixin, Base):
    """Bảng roles — quản lý phân quyền linh hoạt.

    Thiết kế:
    - key: slug cố định dùng trong code để check quyền ("admin", "member")
      Không bao giờ thay đổi key vì code phụ thuộc vào nó.
    - name: tên hiển thị, có thể đổi tự do.
    - is_active: tắt role mà không cần xoá.
    """
    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    key: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    users: Mapped[list["User"]] = relationship(
        back_populates="role",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<Role key={self.key} name={self.name}>"
