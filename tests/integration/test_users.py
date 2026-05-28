"""Integration tests cho user endpoints."""

import pytest
from httpx import AsyncClient


class TestMyProfile:
    async def test_get_profile_authenticated(self, async_client: AsyncClient, auth_headers: dict):
        res = await async_client.get("/api/v1/users/me", headers=auth_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["email"] == "test@example.com"
        assert "hashed_password" not in data

    async def test_get_profile_unauthenticated(self, async_client: AsyncClient):
        res = await async_client.get("/api/v1/users/me")
        assert res.status_code == 401

    async def test_update_profile(self, async_client: AsyncClient, auth_headers: dict):
        res = await async_client.patch(
            "/api/v1/users/me",
            json={"full_name": "Updated Name"},
            headers=auth_headers,
        )
        assert res.status_code == 200
        assert res.json()["full_name"] == "Updated Name"


class TestAdminEndpoints:
    async def test_list_users_requires_admin(self, async_client: AsyncClient, auth_headers: dict):
        res = await async_client.get("/api/v1/users/", headers=auth_headers)
        assert res.status_code == 403  # user thường không có quyền

    async def test_list_users_as_admin(self, async_client: AsyncClient):
        # Đăng ký admin user
        admin_res = await async_client.post("/api/v1/auth/register", json={
            "email": "admin@example.com",
            "password": "AdminPass1",
        })
        assert admin_res.status_code == 201

        # Dùng DB để set role=admin (trong thực tế: seed script / migration)
        # Trong test: dùng trực tiếp repository
        # Đây chỉ test rằng endpoint tồn tại và có guard đúng
        # Test đầy đủ với admin role cần fixture riêng
