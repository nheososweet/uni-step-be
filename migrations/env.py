import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlalchemy.pool import NullPool

# Import Base và tất cả models để alembic nhận diện schema
# Quan trọng: phải import models trước khi dùng Base.metadata
from app.core.config import settings
from app.models.base import Base
from app.models.role import Role  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.token import RefreshToken  # noqa: F401
from app.models.content import Subject, Topic, Lesson, Question  # noqa: F401
from app.models.progress import UserLessonProgress, QuizAttempt, ShortAnswerReview  # noqa: F401
from app.models.gamification import XPTransaction, WeeklyGoal  # noqa: F401

config = context.config

# Đọc DATABASE_URL từ settings (env file) thay vì alembic.ini
# Điều này đảm bảo không bao giờ hardcode credentials
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Chạy migration mà không cần kết nối DB thực (tạo SQL script)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Chạy migration với async engine (asyncpg driver)."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=NullPool,  # NullPool: mỗi migration tạo connection mới, an toàn hơn
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
