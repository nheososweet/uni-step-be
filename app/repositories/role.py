from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.role import Role
from app.repositories.base import BaseRepository


class RoleRepository(BaseRepository[Role]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Role, db)

    async def get_by_key(self, key: str) -> Role | None:
        return await self.get_by(key=key)

    async def get_active_by_key(self, key: str) -> Role | None:
        stmt = select(Role).where(Role.key == key, Role.is_active.is_(True))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
