"""Seed script — tạo dữ liệu mặc định cho hệ thống.

Chạy sau khi migration đã xong:
    python scripts/seed.py

Script này idempotent: chạy nhiều lần không gây lỗi, chỉ tạo nếu chưa tồn tại.
"""
import asyncio
import sys
from pathlib import Path

# Đảm bảo import được app package từ thư mục gốc project
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User

DEFAULT_ROLES = [
    {
        "key": "admin",
        "name": "Administrator",
        "description": "Toan quyen he thong",
    },
    {
        "key": "member",
        "name": "Member",
        "description": "Thanh vien thuong",
    },
]


async def seed_roles(session) -> dict[str, Role]:
    """Tạo roles mặc định. Bỏ qua nếu đã tồn tại. Trả về dict key → Role."""
    roles: dict[str, Role] = {}
    for role_data in DEFAULT_ROLES:
        result = await session.execute(
            select(Role).where(Role.key == role_data["key"])
        )
        role = result.scalar_one_or_none()
        if role is None:
            role = Role(**role_data)
            session.add(role)
            await session.flush()  # flush để lấy id ngay trong transaction
            print(f"  [+] Role created: {role.key} ({role.name})")
        else:
            print(f"  [~] Role already exists: {role.key}")
        roles[role.key] = role
    return roles


async def seed_admin_user(session, admin_role: Role) -> None:
    """Tạo tài khoản admin. Bỏ qua nếu email đã tồn tại."""
    email = settings.ADMIN_EMAIL.lower()
    result = await session.execute(select(User).where(User.email == email))
    existing = result.scalar_one_or_none()
    if existing is not None:
        print(f"  [~] Admin user already exists: {email}")
        return

    admin = User(
        email=email,
        hashed_password=hash_password(settings.ADMIN_PASSWORD),
        full_name="Administrator",
        is_active=True,
        role_id=admin_role.id,
    )
    session.add(admin)
    print(f"  [+] Admin user created: {email}")


async def main() -> None:
    print("=== Seed data ===")
    async with AsyncSessionLocal() as session:
        async with session.begin():
            print("Seeding roles...")
            roles = await seed_roles(session)

            print("Seeding admin user...")
            await seed_admin_user(session, roles["admin"])

    print("=== Done ===")


if __name__ == "__main__":
    asyncio.run(main())
