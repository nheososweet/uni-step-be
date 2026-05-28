from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.token import RefreshToken
from app.repositories.base import BaseRepository


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(RefreshToken, db)

    async def get_valid_by_hash(self, token_hash: str) -> RefreshToken | None:
        """Lấy refresh token còn hiệu lực theo hash."""
        stmt = (
            select(RefreshToken)
            .where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > datetime.now(UTC),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def revoke(self, token: RefreshToken) -> None:
        """Thu hồi token (logout)."""
        token.revoked_at = datetime.now(UTC)
        self.db.add(token)
        await self.db.flush()

    async def revoke_all_for_user(self, user_id: UUID) -> None:
        """Thu hồi tất cả token của một user (logout all devices)."""
        stmt = (
            select(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        result = await self.db.execute(stmt)
        tokens = result.scalars().all()
        now = datetime.now(UTC)
        for token in tokens:
            token.revoked_at = now
            self.db.add(token)
        await self.db.flush()
