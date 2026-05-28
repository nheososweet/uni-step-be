"""Unit tests cho AuthService."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.exceptions.base import ConflictError, UnauthorizedError
from app.models.user import User, UserRole
from app.services.auth import AuthService


def make_mock_user(**kwargs) -> User:
    user = MagicMock(spec=User)
    user.id = kwargs.get("id", uuid4())
    user.email = kwargs.get("email", "user@example.com")
    user.hashed_password = kwargs.get("hashed_password", "hashed")
    user.is_active = kwargs.get("is_active", True)
    user.role = kwargs.get("role", UserRole.USER)
    return user


def make_mock_request(ip: str = "127.0.0.1"):
    req = MagicMock()
    req.client.host = ip
    return req


@pytest.fixture
def service(monkeypatch):
    svc = AuthService(AsyncMock())
    svc.user_repo = AsyncMock()
    svc.token_repo = AsyncMock()
    return svc


class TestLogin:
    async def test_login_success(self, service, monkeypatch):
        user = make_mock_user()
        service.user_repo.get_by_email = AsyncMock(return_value=user)
        service.user_repo.update = AsyncMock(return_value=user)
        service.token_repo.create = AsyncMock(return_value=MagicMock())
        monkeypatch.setattr("app.services.auth.verify_password", lambda p, h: True)

        from app.schemas.auth import LoginRequest
        result = await service.login(LoginRequest(email="user@example.com", password="Pass1"), make_mock_request())

        assert result.access_token
        assert result.refresh_token
        service.user_repo.update.assert_called_once()  # last_login_at được cập nhật

    async def test_login_wrong_password(self, service, monkeypatch):
        service.user_repo.get_by_email = AsyncMock(return_value=make_mock_user())
        monkeypatch.setattr("app.services.auth.verify_password", lambda p, h: False)

        from app.schemas.auth import LoginRequest
        with pytest.raises(UnauthorizedError):
            await service.login(LoginRequest(email="u@e.com", password="WrongPass1"), make_mock_request())

    async def test_login_user_not_found(self, service, monkeypatch):
        service.user_repo.get_by_email = AsyncMock(return_value=None)
        monkeypatch.setattr("app.services.auth.verify_password", lambda p, h: False)

        from app.schemas.auth import LoginRequest
        with pytest.raises(UnauthorizedError):
            await service.login(LoginRequest(email="noone@e.com", password="Pass1"), make_mock_request())

    async def test_login_inactive_user(self, service, monkeypatch):
        user = make_mock_user(is_active=False)
        service.user_repo.get_by_email = AsyncMock(return_value=user)
        monkeypatch.setattr("app.services.auth.verify_password", lambda p, h: True)

        from app.schemas.auth import LoginRequest
        with pytest.raises(UnauthorizedError):
            await service.login(LoginRequest(email="u@e.com", password="Pass1"), make_mock_request())


class TestRefresh:
    async def test_refresh_success(self, service, monkeypatch):
        stored_token = MagicMock()
        stored_token.user_id = uuid4()
        service.token_repo.get_valid_by_hash = AsyncMock(return_value=stored_token)
        service.user_repo.get = AsyncMock(return_value=make_mock_user(id=stored_token.user_id))
        service.token_repo.revoke = AsyncMock()
        service.token_repo.create = AsyncMock()
        monkeypatch.setattr("app.services.auth.hash_refresh_token", lambda t: "hash")

        result = await service.refresh("valid_token")

        assert result.access_token
        assert result.refresh_token
        service.token_repo.revoke.assert_called_once_with(stored_token)

    async def test_refresh_invalid_token(self, service):
        service.token_repo.get_valid_by_hash = AsyncMock(return_value=None)

        with pytest.raises(UnauthorizedError):
            await service.refresh("invalid_token")
