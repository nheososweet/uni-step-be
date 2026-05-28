import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class cho tất cả ORM models.

    Dùng DeclarativeBase mới của SQLAlchemy 2.0 thay vì declarative_base() cũ.
    """
    pass


class UUIDMixin:
    """Primary key là UUID v4.

    Lý do dùng UUID thay int:
    - Không lộ số lượng record qua URL (tránh enumeration attack)
    - An toàn khi merge data từ nhiều DB hoặc shard
    - Có thể generate ở client trước khi insert
    """
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class TimestampMixin:
    """Tự động ghi created_at và updated_at.

    server_default: DB tự set khi insert, không phụ thuộc vào application timezone.
    onupdate: SQLAlchemy tự update khi có thay đổi.
    """
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
