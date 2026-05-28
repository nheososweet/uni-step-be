from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

# echo=True chỉ bật khi DEBUG để xem SQL queries trong development
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,   # kiểm tra connection trước khi dùng, tránh stale connections
    pool_size=10,
    max_overflow=20,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # tránh lazy-load lỗi sau commit trong async context
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: cung cấp AsyncSession cho mỗi request.

    Dùng session.begin() để tự động:
    - COMMIT khi request thành công
    - ROLLBACK khi có exception
    Session tự đóng sau khi yield dù có lỗi hay không.
    """
    async with AsyncSessionLocal() as session:
        async with session.begin():
            yield session
