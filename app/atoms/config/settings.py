"""Centralized application settings using pydantic-settings."""

import os
from functools import lru_cache
from typing import Any, Literal

from pydantic import Field, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    ENVIRONMENT: Literal["development", "testing", "staging", "production"] = Field(
        default="development",
        description="Application environment",
    )
    DEBUG: bool = Field(
        default=False,
        description="Debug mode flag",
    )

    # Database
    DATABASE_URL: PostgresDsn | str = Field(
        default="postgresql+asyncpg://fantasy_user:fantasy_pass@localhost:5432/fantasy_basketball",
        description="Primary database connection URL",
    )
    DATABASE_POOL_SIZE: int = Field(
        default=10,
        description="Database connection pool size",
    )
    DATABASE_MAX_OVERFLOW: int = Field(
        default=20,
        description="Maximum overflow connections",
    )
    DATABASE_ECHO: bool = Field(
        default=False,
        description="Echo SQL statements",
    )

    # Redis Cache
    REDIS_URL: RedisDsn | str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )
    REDIS_TTL: int = Field(
        default=3600,
        description="Default cache TTL in seconds",
    )
    REDIS_MAX_CONNECTIONS: int = Field(
        default=10,
        description="Maximum Redis connections",
    )

    # External APIs
    NBA_API_BASE_URL: str = Field(
        default="https://api.sportsdata.io/v3/nba",
        description="NBA API base URL",
    )
    NBA_API_KEY: str | None = Field(
        default=None,
        description="NBA API key",
    )
    NBA_API_TIMEOUT: int = Field(
        default=30,
        description="NBA API request timeout in seconds",
    )
    NBA_API_RETRY_COUNT: int = Field(
        default=3,
        description="Number of retries for failed API calls",
    )

    # Security
    SECRET_KEY: str = Field(
        default="your-secret-key-here-change-in-production",
        description="Application secret key for JWT and other cryptographic operations",
    )
    JWT_ALGORITHM: str = Field(
        default="HS256",
        description="JWT signing algorithm",
    )
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        description="JWT access token expiration time in minutes",
    )
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7,
        description="JWT refresh token expiration time in days",
    )
    PASSWORD_MIN_LENGTH: int = Field(
        default=8,
        description="Minimum password length",
    )
    BCRYPT_ROUNDS: int = Field(
        default=12,
        description="Bcrypt hashing rounds",
    )

    # CORS
    CORS_ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="Allowed CORS origins",
    )
    CORS_ALLOW_CREDENTIALS: bool = Field(
        default=True,
        description="Allow credentials in CORS requests",
    )

    # Application
    APP_NAME: str = Field(
        default="Fantasy Hoops",
        description="Application name",
    )
    APP_VERSION: str = Field(
        default="0.1.0",
        description="Application version",
    )
    APP_HOST: str = Field(
        default="0.0.0.0",
        description="Application host",
    )
    APP_PORT: int = Field(
        default=8000,
        description="Application port",
    )
    APP_WORKERS: int = Field(
        default=1,
        description="Number of application workers",
    )

    # Logging
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level",
    )
    LOG_FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log message format",
    )
    LOG_FILE: str | None = Field(
        default=None,
        description="Log file path (None for stdout only)",
    )

    # Feature Flags
    ENABLE_CACHE: bool = Field(
        default=True,
        description="Enable Redis caching",
    )
    ENABLE_API_RATE_LIMITING: bool = Field(
        default=True,
        description="Enable API rate limiting",
    )
    ENABLE_USER_REGISTRATION: bool = Field(
        default=True,
        description="Enable new user registration",
    )

    # Testing (these override main settings in test environment)
    TEST_DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///:memory:",
        description="Test database URL",
    )
    SYNC_TEST_DATABASE_URL: str = Field(
        default="sqlite:///:memory:",
        description="Synchronous test database URL",
    )
    TEST_DB_ECHO: bool = Field(
        default=False,
        description="Echo SQL in tests",
    )

    @field_validator("DATABASE_URL", "REDIS_URL")
    @classmethod
    def validate_urls(cls, v: Any) -> Any:
        """Validate that URLs are properly formatted."""
        if isinstance(v, str):
            return v
        return str(v)

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str, info: Any) -> str:
        """Ensure secret key is changed in production."""
        if (
            info.data.get("ENVIRONMENT") == "production"
            and v == "your-secret-key-here-change-in-production"
        ):
            raise ValueError("SECRET_KEY must be changed in production")
        return v

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Set debug mode based on environment."""
        return v.lower()

    def __init__(self, **kwargs: Any) -> None:
        """Initialize settings with environment-specific overrides."""
        super().__init__(**kwargs)

        # Auto-enable debug in development
        if self.ENVIRONMENT == "development" and not os.getenv("DEBUG"):
            self.DEBUG = True

        # Use test database in testing environment
        if self.ENVIRONMENT == "testing":
            self.DATABASE_URL = self.TEST_DATABASE_URL

    @property
    def database_url_sync(self) -> str:
        """Get synchronous database URL (for Alembic migrations)."""
        url = str(self.DATABASE_URL)
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql://")
        if url.startswith("sqlite+aiosqlite://"):
            return url.replace("sqlite+aiosqlite://", "sqlite://")
        return url

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.ENVIRONMENT == "production"

    @property
    def is_testing(self) -> bool:
        """Check if running in test environment."""
        return self.ENVIRONMENT == "testing"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.ENVIRONMENT == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
