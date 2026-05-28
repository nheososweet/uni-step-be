"""Test fixtures dùng chung cho toàn bộ test suite.

Chiến lược:
- Mỗi test chạy trong một transaction riêng, rollback sau khi xong
  → DB sạch giữa các test mà không cần truncate bảng
- async_client dùng httpx.AsyncClient để test endpoint async
- Dependency override: thay get_db bằng test session để tránh side effects
"""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.main import app
from app.models.base import Base

# SQLite in-memory cho test — không cần PostgreSQL khi chạy unit/integration test
# Đổi thành PostgreSQL test URL nếu muốn test với DB thực
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine):
    """Mỗi test nhận một session độc lập, rollback sau khi xong."""
    async_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        async with session.begin():
            yield session
            await session.rollback()


@pytest_asyncio.fixture
async def async_client(db_session: AsyncSession):
    """AsyncClient với DB được override bằng test session."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Helper fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def test_user(async_client: AsyncClient):
    """Tạo user và trả về thông tin đăng ký."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "TestPass1",
            "full_name": "Test User",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest_asyncio.fixture
async def auth_headers(test_user: dict):
    """Authorization header với access token của test_user."""
    return {"Authorization": f"Bearer {test_user['access_token']}"}
