import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.exceptions.base import BadRequestError, ConflictError, NotFoundError
from app.models.user import User
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository
from app.schemas.user import ChangePasswordRequest, UserAdminUpdate, UserCreate, UserUpdate


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepository(db)
        self.role_repo = RoleRepository(db)

    async def create(self, data: UserCreate) -> User:
        if await self.repo.email_exists(data.email):
            raise ConflictError(f"Email '{data.email}' is already registered")

        member_role = await self.role_repo.get_active_by_key("member")
        if member_role is None:
            raise BadRequestError("Default role 'member' not found. Please run seed data first.")

        return await self.repo.create({
            "email": data.email.lower(),
            "hashed_password": hash_password(data.password),
            "full_name": data.full_name,
            "role_id": member_role.id,
        })

    async def get_by_id(self, user_id: uuid.UUID) -> User:
        user = await self.repo.get(user_id)
        if user is None:
            raise NotFoundError(f"User {user_id} not found")
        return user

    async def list_users(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> tuple[list[User], int]:
        return await self.repo.search(page=page, page_size=page_size, search=search)

    async def update_profile(self, user: User, data: UserUpdate) -> User:
        update_data = data.model_dump(exclude_none=True)
        if not update_data:
            return user
        return await self.repo.update(user, update_data)

    async def admin_update(self, user_id: uuid.UUID, data: UserAdminUpdate) -> User:
        user = await self.get_by_id(user_id)
        update_data = data.model_dump(exclude_none=True)

        # Nếu admin muốn thay đổi role, tra cứu role_id theo key
        if "role_key" in update_data:
            role_key = update_data.pop("role_key")
            role = await self.role_repo.get_active_by_key(role_key)
            if role is None:
                raise NotFoundError(f"Role '{role_key}' not found or inactive")
            update_data["role_id"] = role.id

        if not update_data:
            return user
        return await self.repo.update(user, update_data)

    async def change_password(self, user: User, data: ChangePasswordRequest) -> None:
        if not verify_password(data.current_password, user.hashed_password):
            raise BadRequestError("Current password is incorrect")
        await self.repo.update(user, {"hashed_password": hash_password(data.new_password)})

    async def delete(self, user_id: uuid.UUID) -> None:
        user = await self.get_by_id(user_id)
        await self.repo.delete(user)
