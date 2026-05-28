from fastapi import Request

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    refresh_token_expires_at,
    verify_password,
)
from app.exceptions.base import BadRequestError, ConflictError, UnauthorizedError
from app.models.user import User
from app.repositories.role import RoleRepository
from app.repositories.token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import AccessTokenResponse, LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserRead


def _build_token_response(
    user: User,
    access_token: str,
    raw_refresh_token: str,
) -> TokenResponse:
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh_token,
        user=UserRead.model_validate(user),
    )


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.token_repo = RefreshTokenRepository(db)
        self.role_repo = RoleRepository(db)

    async def register(self, data: RegisterRequest) -> TokenResponse:
        if await self.user_repo.email_exists(data.email):
            raise ConflictError(f"Email '{data.email}' is already registered")

        # Lấy role mặc định "member" — phải chạy seed trước
        member_role = await self.role_repo.get_active_by_key("member")
        if member_role is None:
            raise BadRequestError("Default role 'member' not found. Please run seed data first.")

        user = await self.user_repo.create({
            "email": data.email.lower(),
            "hashed_password": hash_password(data.password),
            "full_name": data.full_name,
            "role_id": member_role.id,
        })

        return await self._issue_tokens(user)

    async def login(self, data: LoginRequest, request: Request) -> TokenResponse:
        user = await self.user_repo.get_by_email(data.email.lower())
        if user is None or not verify_password(data.password, user.hashed_password):
            raise UnauthorizedError("Incorrect email or password")

        if not user.is_active:
            raise UnauthorizedError("Account is disabled")

        # Cập nhật audit fields
        from datetime import UTC, datetime
        client_ip = request.client.host if request.client else None
        await self.user_repo.update(user, {
            "last_login_at": datetime.now(UTC),
            "last_login_ip": client_ip,
        })

        return await self._issue_tokens(user)

    async def refresh(self, raw_token: str) -> AccessTokenResponse:
        """Đổi refresh token lấy access token mới.

        Token rotation: refresh token cũ bị revoke, cấp token mới.
        Nếu token đã bị revoke → có thể là replay attack → reject.
        """
        token_hash = hash_refresh_token(raw_token)
        stored = await self.token_repo.get_valid_by_hash(token_hash)
        if stored is None:
            raise UnauthorizedError("Invalid or expired refresh token")

        user = await self.user_repo.get(stored.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("User not found or disabled")

        # Revoke token cũ
        await self.token_repo.revoke(stored)

        # Cấp token mới
        new_access = create_access_token(str(user.id))
        new_raw_refresh = generate_refresh_token()
        await self.token_repo.create({
            "user_id": user.id,
            "token_hash": hash_refresh_token(new_raw_refresh),
            "expires_at": refresh_token_expires_at(),
        })

        return AccessTokenResponse(
            access_token=new_access,
            refresh_token=new_raw_refresh,
        )

    async def logout(self, raw_token: str) -> None:
        """Thu hồi refresh token — logout khỏi thiết bị hiện tại."""
        token_hash = hash_refresh_token(raw_token)
        stored = await self.token_repo.get_valid_by_hash(token_hash)
        if stored:
            await self.token_repo.revoke(stored)

    async def _issue_tokens(self, user: User) -> TokenResponse:
        access_token = create_access_token(str(user.id))
        raw_refresh = generate_refresh_token()
        await self.token_repo.create({
            "user_id": user.id,
            "token_hash": hash_refresh_token(raw_refresh),
            "expires_at": refresh_token_expires_at(),
        })
        return _build_token_response(user, access_token, raw_refresh)
