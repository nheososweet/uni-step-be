import enum
import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class QuestionType(enum.StrEnum):
    MULTIPLE_CHOICE = "multiple_choice"
    FILL_IN_BLANK = "fill_in_blank"
    SHORT_ANSWER = "short_answer"
    MATCHING = "matching"


class Difficulty(enum.StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Subject(UUIDMixin, TimestampMixin, Base):
    """Môn học: Toán, Tiếng Anh, Ngữ văn, ..."""
    __tablename__ = "subjects"
    __table_args__ = (
        # Tránh duplicate môn học cùng tên trong cùng khối lớp
        UniqueConstraint("name", "grade_level", name="uq_subject_name_grade"),
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    icon: Mapped[str | None] = mapped_column(String(10), nullable=True)
    grade_level: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    topics: Mapped[list["Topic"]] = relationship(
        back_populates="subject",
        cascade="all, delete-orphan",
        order_by="Topic.order",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<Subject name={self.name} grade={self.grade_level}>"


class Topic(UUIDMixin, TimestampMixin, Base):
    """Chương / Chapter trong một môn học."""
    __tablename__ = "topics"

    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # lazy="select": tránh N+1 inversion khi list nhiều topics — load parent theo yêu cầu
    subject: Mapped["Subject"] = relationship(back_populates="topics", lazy="select")
    lessons: Mapped[list["Lesson"]] = relationship(
        back_populates="topic",
        cascade="all, delete-orphan",
        order_by="Lesson.order",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<Topic name={self.name}>"


class Lesson(UUIDMixin, TimestampMixin, Base):
    """Bài học trong một chương. Nội dung lưu dạng Markdown (hỗ trợ LaTeX)."""
    __tablename__ = "lessons"

    topic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    content_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    topic: Mapped["Topic"] = relationship(back_populates="lessons", lazy="select")
    questions: Mapped[list["Question"]] = relationship(
        back_populates="lesson",
        cascade="all, delete-orphan",
        order_by="Question.order",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<Lesson title={self.title}>"


class Question(UUIDMixin, TimestampMixin, Base):
    """Câu hỏi luyện tập thuộc một bài học.

    content_json structure per type:
    - multiple_choice: {"options": [{"id": "a", "text": "...", "is_correct": bool}]}
    - fill_in_blank:   {"blanks": [{"answer": "5/6", "alternatives": ["5⁄6"]}]}
    - short_answer:    {"sample_answer": "...", "keywords": [...]}
    - matching:        {"left": [...], "right": [...], "pairs": [["l_id", "r_id"]]}
    """
    __tablename__ = "questions"

    lesson_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[QuestionType] = mapped_column(
        SAEnum(QuestionType, name="questiontype", create_type=True,
               values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    content_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(
        SAEnum(Difficulty, name="difficulty", create_type=True,
               values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=Difficulty.MEDIUM,
    )
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    lesson: Mapped["Lesson"] = relationship(back_populates="questions", lazy="select")

    def __repr__(self) -> str:
        return f"<Question type={self.type} lesson_id={self.lesson_id}>"
