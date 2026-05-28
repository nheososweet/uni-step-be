import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# Argon2 là thuật toán hash password hiện đại, chống GPU attack tốt hơn bcrypt
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------

def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# ---------------------------------------------------------------------------
# JWT — Access Token (stateless, ngắn hạn)
# ---------------------------------------------------------------------------

def create_access_token(subject: str) -> str:
    """Tạo JWT access token.

    subject: thường là user_id (string). Không đưa thông tin nhạy cảm vào đây
    vì payload chỉ được base64, không encrypt.
    """
    expire = datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.now(UTC),
        "type": "access",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> str:
    """Decode và validate JWT, trả về subject (user_id).

    Raise JWTError nếu token invalid hoặc hết hạn.
    """
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    if payload.get("type") != "access":
        raise JWTError("Invalid token type")
    sub: str | None = payload.get("sub")
    if sub is None:
        raise JWTError("Missing subject")
    return sub


# ---------------------------------------------------------------------------
# Refresh Token (opaque, lưu hash vào DB để có thể revoke)
# ---------------------------------------------------------------------------

def generate_refresh_token() -> str:
    """Tạo refresh token ngẫu nhiên 64 bytes (128 hex chars).

    Token thô chỉ tồn tại trong response — DB chỉ lưu hash của nó.
    """
    return secrets.token_hex(64)


def hash_refresh_token(token: str) -> str:
    """SHA-256 hash của refresh token để lưu vào DB."""
    return hashlib.sha256(token.encode()).hexdigest()


def refresh_token_expires_at() -> datetime:
    return datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
