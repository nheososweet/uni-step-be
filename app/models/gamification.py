import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.models.base import Base, UUIDMixin


class XPTransaction(UUIDMixin, Base):
    """Ghi nhận mỗi lần user nhận XP. Append-only — không update/delete.

    source_type values: "quiz_correct", "lesson_complete", "achievement"
    source_id: UUID tham chiếu không enforce FK — tránh coupling với nhiều bảng khác.
    Composite index (user_id, created_at): phục vụ query today_xp và streak hiệu quả.
    CheckConstraint amount > 0: đảm bảo XP không âm ở tầng DB.
    """
    __tablename__ = "xp_transactions"
    __table_args__ = (
        # Composite index cho query today_xp và streak (user + date range)
        Index("ix_xp_transactions_user_created", "user_id", "created_at"),
        CheckConstraint("amount > 0", name="ck_xp_amount_positive"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<XPTransaction user={self.user_id} amount={self.amount} type={self.source_type}>"


class WeeklyGoal(UUIDMixin, Base):
    """Mục tiêu học tập theo tuần. UniqueConstraint(user_id, week_start).

    week_start: Monday của tuần (UTC date).
    CheckConstraint đảm bảo completed_days không vượt target_days và không âm.
    """
    __tablename__ = "weekly_goals"
    __table_args__ = (
        UniqueConstraint("user_id", "week_start", name="uq_user_week"),
        CheckConstraint("completed_days <= target_days", name="ck_completed_le_target"),
        CheckConstraint("completed_days >= 0", name="ck_completed_non_negative"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    target_days: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    completed_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    def __repr__(self) -> str:
        return f"<WeeklyGoal user={self.user_id} week={self.week_start}>"
