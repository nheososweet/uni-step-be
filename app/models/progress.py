import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, Text, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.models.base import Base, TimestampMixin, UUIDMixin


class ProgressStatus(enum.StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class UserLessonProgress(UUIDMixin, TimestampMixin, Base):
    """Trạng thái học bài của từng học sinh.

    UniqueConstraint(user_id, lesson_id) — mỗi user chỉ có 1 record per lesson.
    score: Float (0.0–1.0), tính từ quiz attempts (correct / total).
    RESTRICT trên user_id: không xóa user khi còn progress records.
    """
    __tablename__ = "user_lesson_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_user_lesson"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[ProgressStatus] = mapped_column(
        SAEnum(ProgressStatus, name="progressstatus", create_type=True,
               values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=ProgressStatus.NOT_STARTED,
    )
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    def __repr__(self) -> str:
        return f"<UserLessonProgress user={self.user_id} status={self.status}>"


class QuizAttempt(UUIDMixin, Base):
    """Một lần trả lời câu hỏi của học sinh. Append-only — không update sau khi tạo.

    is_correct=None: short_answer đang chờ admin review.
    Không dùng TimestampMixin (chỉ cần answered_at, không cần updated_at).
    Composite index (user_id, question_id): phục vụ query kiểm tra user đã trả lời chưa.
    """
    __tablename__ = "quiz_attempts"
    __table_args__ = (
        # Composite index cho query: đã trả lời question này chưa? / progress per lesson
        Index("ix_quiz_attempts_user_question", "user_id", "question_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    response_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    review: Mapped["ShortAnswerReview | None"] = relationship(
        back_populates="attempt",
        cascade="all, delete-orphan",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<QuizAttempt user={self.user_id} correct={self.is_correct}>"


class ShortAnswerReview(UUIDMixin, TimestampMixin, Base):
    """Admin review cho câu tự luận. Mỗi attempt chỉ có 1 review (unique attempt_id)."""
    __tablename__ = "short_answer_reviews"

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    reviewer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0–1.0
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # lazy="select": tránh join không cần thiết khi chỉ cần review info
    attempt: Mapped["QuizAttempt"] = relationship(back_populates="review", lazy="select")

    def __repr__(self) -> str:
        return f"<ShortAnswerReview attempt={self.attempt_id} score={self.score}>"
