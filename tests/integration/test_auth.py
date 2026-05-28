"""Integration tests cho auth endpoints — full flow qua HTTP."""

import pytest
from httpx import AsyncClient


class TestRegister:
    async def test_register_success(self, async_client: AsyncClient):
        res = await async_client.post("/api/v1/auth/register", json={
            "email": "new@example.com",
            "password": "NewPass1",
            "full_name": "New User",
        })
        assert res.status_code == 201
        data = res.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["user"]["email"] == "new@example.com"
        assert "hashed_password" not in str(data)  # không bao giờ expose password hash

    async def test_register_duplicate_email(self, async_client: AsyncClient):
        payload = {"email": "dup@example.com", "password": "DupPass1"}
        await async_client.post("/api/v1/auth/register", json=payload)
        res = await async_client.post("/api/v1/auth/register", json=payload)
        assert res.status_code == 409

    async def test_register_weak_password(self, async_client: AsyncClient):
        res = await async_client.post("/api/v1/auth/register", json={
            "email": "weak@example.com",
            "password": "short",
        })
        assert res.status_code == 422


class TestLogin:
    async def test_login_success(self, async_client: AsyncClient, test_user: dict):
        res = await async_client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "TestPass1",
        })
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["user"]["last_login_at"] is not None  # audit field được ghi

    async def test_login_wrong_password(self, async_client: AsyncClient, test_user: dict):
        res = await async_client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "WrongPass1",
        })
        assert res.status_code == 401


class TestRefreshAndLogout:
    async def test_full_token_flow(self, async_client: AsyncClient, test_user: dict):
        refresh_token = test_user["refresh_token"]

        # Refresh
        res = await async_client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert res.status_code == 200
        new_tokens = res.json()
        assert new_tokens["access_token"] != test_user["access_token"]
        assert new_tokens["refresh_token"] != refresh_token  # token rotation

        # Cũ token không dùng được nữa
        res2 = await async_client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert res2.status_code == 401

        # Logout bằng token mới
        res3 = await async_client.post("/api/v1/auth/logout", json={"refresh_token": new_tokens["refresh_token"]})
        assert res3.status_code == 204

        # Sau logout, token mới cũng không dùng được
        res4 = await async_client.post("/api/v1/auth/refresh", json={"refresh_token": new_tokens["refresh_token"]})
        assert res4.status_code == 401


class TestChangePassword:
    async def test_change_password_success(self, async_client: AsyncClient, test_user: dict, auth_headers: dict):
        res = await async_client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "TestPass1", "new_password": "NewPass2"},
            headers=auth_headers,
        )
        assert res.status_code == 204

        # Login với password mới
        login_res = await async_client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "NewPass2",
        })
        assert login_res.status_code == 200

    async def test_change_password_wrong_current(self, async_client: AsyncClient, auth_headers: dict):
        res = await async_client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "WrongPass1", "new_password": "NewPass2"},
            headers=auth_headers,
        )
        assert res.status_code == 400
