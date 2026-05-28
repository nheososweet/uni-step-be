from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # ------------------------------------------------------------------
    # App
    # ------------------------------------------------------------------
    APP_NAME: str = "FastAPI Template"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # ------------------------------------------------------------------
    # Database
    # asyncpg driver: postgresql+asyncpg://user:pass@host:port/db
    # ------------------------------------------------------------------
    DATABASE_URL: str

    # ------------------------------------------------------------------
    # Security / JWT
    # ------------------------------------------------------------------
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ------------------------------------------------------------------
    # CORS
    # Lưu dạng string phân cách bằng dấu phẩy, validator tách thành list
    # ------------------------------------------------------------------
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    # ------------------------------------------------------------------
    # Seed data — tài khoản admin khởi tạo
    # ------------------------------------------------------------------
    ADMIN_EMAIL: str = "admin@gmail.com"
    ADMIN_PASSWORD: str = "123123123"

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_origins(cls, v: str) -> str:
        return v

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    """Singleton — đọc .env một lần duy nhất, cache lại."""
    return Settings()


# Shortcut để dùng trực tiếp trong module khác mà không cần Depends
settings = get_settings()
