"""Unit tests cho UserService — mock repository để không cần DB."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.exceptions.base import BadRequestError, ConflictError, NotFoundError
from app.models.user import User, UserRole
from app.schemas.user import ChangePasswordRequest, UserUpdate
from app.services.user import UserService


def make_mock_user(**kwargs) -> User:
    user = MagicMock(spec=User)
    user.id = kwargs.get("id", uuid4())
    user.email = kwargs.get("email", "user@example.com")
    user.hashed_password = kwargs.get("hashed_password", "hashed")
    user.full_name = kwargs.get("full_name", "Test User")
    user.is_active = kwargs.get("is_active", True)
    user.role = kwargs.get("role", UserRole.USER)
    return user


@pytest.fixture
def mock_db():
    return AsyncMock()


@pytest.fixture
def service(mock_db, monkeypatch):
    svc = UserService(mock_db)
    svc.repo = AsyncMock()
    return svc


class TestCreateUser:
    async def test_creates_user_successfully(self, service):
        service.repo.email_exists = AsyncMock(return_value=False)
        service.repo.create = AsyncMock(return_value=make_mock_user())

        from app.schemas.user import UserCreate
        result = await service.create(UserCreate(email="new@example.com", password="NewPass1"))

        service.repo.create.assert_called_once()
        call_args = service.repo.create.call_args[0][0]
        assert call_args["email"] == "new@example.com"
        assert "hashed_password" in call_args
        assert call_args["hashed_password"] != "NewPass1"  # phải được hash

    async def test_raises_conflict_if_email_exists(self, service):
        service.repo.email_exists = AsyncMock(return_value=True)

        from app.schemas.user import UserCreate
        with pytest.raises(ConflictError):
            await service.create(UserCreate(email="exists@example.com", password="TestPass1"))


class TestGetById:
    async def test_returns_user_when_found(self, service):
        uid = uuid4()
        service.repo.get = AsyncMock(return_value=make_mock_user(id=uid))
        result = await service.get_by_id(uid)
        assert result.id == uid

    async def test_raises_not_found_when_missing(self, service):
        service.repo.get = AsyncMock(return_value=None)
        with pytest.raises(NotFoundError):
            await service.get_by_id(uuid4())


class TestChangePassword:
    async def test_changes_password_with_correct_current(self, service, monkeypatch):
        user = make_mock_user()
        user.hashed_password = "correct_hash"
        monkeypatch.setattr("app.services.user.verify_password", lambda p, h: True)
        monkeypatch.setattr("app.services.user.hash_password", lambda p: "new_hash")
        service.repo.update = AsyncMock(return_value=user)

        await service.change_password(
            user,
            ChangePasswordRequest(current_password="OldPass1", new_password="NewPass1"),
        )

        service.repo.update.assert_called_once_with(user, {"hashed_password": "new_hash"})

    async def test_raises_bad_request_with_wrong_current(self, service, monkeypatch):
        user = make_mock_user()
        monkeypatch.setattr("app.services.user.verify_password", lambda p, h: False)

        with pytest.raises(BadRequestError):
            await service.change_password(
                user,
                ChangePasswordRequest(current_password="WrongPass1", new_password="NewPass1"),
            )
