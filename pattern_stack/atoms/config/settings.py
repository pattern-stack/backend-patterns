"""Core application settings using pydantic BaseSettings."""

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Core application settings with environment variable support."""

    # Application
    APP_NAME: str = "Pattern Stack Application"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "testing", "staging", "production"] = (
        "development"
    )
    DEBUG: bool = Field(default=False, description="Enable debug mode")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")

    # API Configuration
    API_V1_PREFIX: str = "/api/v1"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 1

    # Security
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    ALLOWED_HOSTS: list[str] = Field(default_factory=lambda: ["*"])

    # CORS Configuration
    CORS_ALLOW_ORIGINS: str = Field(default="http://localhost:3000")
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = Field(
        default_factory=lambda: ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"]
    )
    CORS_ALLOW_HEADERS: list[str] = Field(default_factory=lambda: ["*"])

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 100

    # Database Configuration
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://pattern_stack:password@localhost:5432/pattern_stack",
        description="Primary database connection URL",
    )
    DATABASE_ECHO: bool = Field(default=False, description="Enable SQL query logging")
    DATABASE_POOL_SIZE: int = Field(
        default=10, description="Database connection pool size"
    )
    DATABASE_MAX_OVERFLOW: int = Field(
        default=20, description="Database max overflow connections"
    )
    DATABASE_POOL_TIMEOUT: int = Field(
        default=30, description="Database pool timeout in seconds"
    )
    DATABASE_POOL_RECYCLE: int = Field(
        default=3600, description="Database pool recycle time in seconds"
    )

    # Test Database Configuration
    TEST_DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///:memory:",
        description="Test database connection URL",
    )
    SYNC_TEST_DATABASE_URL: str = Field(
        default="sqlite:///:memory:",
        description="Synchronous test database connection URL",
    )
    TEST_DB_ECHO: bool = Field(
        default=False, description="Enable SQL query logging in tests"
    )

    # Authentication & JWT
    JWT_SECRET_KEY: str = Field(
        default_factory=lambda: os.getenv("JWT_SECRET_KEY")
        or secrets.token_urlsafe(32),
        description="JWT secret key - should be set via environment variable in production",
    )
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    JWT_ISSUER: str = "pattern-stack"
    JWT_AUDIENCE: str = "pattern-stack-users"

    # Password Configuration
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_REQUIRE_UPPERCASE: bool = True
    PASSWORD_REQUIRE_LOWERCASE: bool = True
    PASSWORD_REQUIRE_DIGITS: bool = True
    PASSWORD_REQUIRE_SYMBOLS: bool = True
    PASSWORD_BCRYPT_ROUNDS: int = 12

    # Redis Configuration (Optional)
    REDIS_URL: str | None = Field(
        default=None, description="Redis connection URL for caching and sessions"
    )
    REDIS_ENABLED: bool = Field(
        default_factory=lambda: bool(os.getenv("REDIS_URL")),
        description="Enable Redis features (auto-enabled when REDIS_URL is set)",
    )
    REDIS_TIMEOUT: int = Field(
        default=5, description="Redis operation timeout in seconds"
    )
    REDIS_MAX_CONNECTIONS: int = Field(
        default=20, description="Redis connection pool size"
    )

    # Cache Configuration
    CACHE_TTL_DEFAULT: int = Field(
        default=300, description="Default cache TTL in seconds"
    )
    CACHE_TTL_USER_SESSION: int = Field(
        default=3600, description="User session cache TTL"
    )
    # Cache Subsystem Settings
    CACHE_BACKEND: Literal["memory", "redis"] = Field(
        default="memory", description="Cache backend type"
    )
    CACHE_NAMESPACE_DEFAULT: str = Field(
        default="default", description="Default cache namespace"
    )
    CACHE_MAX_SIZE: int = Field(
        default=10000, description="Maximum number of entries for in-memory cache"
    )
    CACHE_ALLOW_GLOBAL_CLEAR: bool = Field(
        default=False,
        description=(
            "Allow cache.clear(None) to flush entire backend (dangerous; enable only in tests)."
        ),
    )

    # Broadcast Subsystem Settings
    BROADCAST_BACKEND: Literal["memory", "redis", "noop"] = Field(
        default="memory",
        description="Broadcast backend type for event broadcasting",
    )
    BROADCAST_CHANNEL_PREFIX: str = Field(
        default="sync",
        description="Prefix for broadcast channel names (used by Redis pub/sub)",
    )

    # Storage Subsystem Settings
    STORAGE_BACKEND: Literal["s3"] = Field(
        default="s3", description="Storage backend type"
    )
    STORAGE_BUCKET_MAPPINGS: dict[str, str] = Field(
        default_factory=lambda: {
            "attachments": "uploads",
            "templates": "sales-patterns",
            "exports": "sales-patterns",
            "system": "sales-patterns",
            "test": "test-data",
        },
        description="Mapping of storage categories to S3 bucket names",
    )

    # Storage Configuration (S3/MinIO)
    STORAGE_ENDPOINT: str | None = Field(
        default=None,
        description="Custom S3 endpoint URL (for MinIO). If None, uses AWS S3.",
    )
    STORAGE_ACCESS_KEY: str | None = Field(
        default=None, description="S3/MinIO access key ID"
    )
    STORAGE_SECRET_KEY: str | None = Field(
        default=None, description="S3/MinIO secret access key"
    )
    STORAGE_REGION: str = Field(default="us-east-1", description="AWS region")
    STORAGE_USE_SSL: bool = Field(
        default=True, description="Use SSL for S3 connections"
    )

    # Security Limits Configuration
    RATE_LIMIT_MAX_ATTEMPTS: int = Field(
        default=5, description="Maximum attempts allowed in rate limit window"
    )
    RATE_LIMIT_WINDOW_SECONDS: int = Field(
        default=60, description="Rate limit time window in seconds"
    )
    RATE_LIMIT_STORAGE_MAX_SIZE: int = Field(
        default=10000, description="Maximum size of in-memory rate limit storage"
    )
    PASSWORD_HISTORY_CHECK_LIMIT: int = Field(
        default=5, description="Number of previous passwords to check"
    )
    PASSWORD_VERIFICATION_TIMEOUT_MS: int = Field(
        default=200,
        description="Maximum time for password verification in milliseconds",
    )
    TOKEN_BLACKLIST_TTL_SECONDS: int = Field(
        default=86400, description="Token blacklist entry TTL in seconds (24 hours)"
    )
    TOKEN_JTI_STORAGE_LIMIT: int = Field(
        default=100000, description="Maximum number of JTI tokens to store"
    )
    MAX_INPUT_LENGTH_DEFAULT: int = Field(
        default=10000, description="Default maximum input length"
    )

    # Pattern Change Tracking Configuration
    PATTERN_MAX_SERIALIZED_SIZE: int = Field(
        default=10000,
        description="Maximum size for serialized values in change tracking (characters)",
    )
    PATTERN_CONTEXT_LOG_LEVEL: str = Field(
        default="DEBUG",
        description="Log level for user context changes (DEBUG, INFO, WARNING)",
    )

    # Circuit Breaker Configuration for Event Emission
    PATTERN_CIRCUIT_BREAKER_THRESHOLD: int = Field(
        default=10,
        description="Number of failures before circuit breaker opens",
    )
    PATTERN_CIRCUIT_BREAKER_RESET_TIME: int = Field(
        default=60,
        description="Time in seconds before circuit breaker resets after opening",
    )
    PATTERN_CIRCUIT_BREAKER_ENABLED: bool = Field(
        default=True,
        description="Enable circuit breaker for event emission",
    )
    MAX_HTML_INPUT_LENGTH: int = Field(
        default=50000, description="Maximum HTML input length"
    )
    MAX_PROXY_CHAIN_LENGTH: int = Field(
        default=5, description="Maximum allowed proxy chain length"
    )
    TRUSTED_PROXY_NETWORKS: list[str] = Field(
        default_factory=list, description="List of trusted proxy network CIDR blocks"
    )
    CACHE_TTL_API_RESPONSE: int = Field(
        default=60, description="API response cache TTL"
    )

    # Performance Configuration
    SIGNATURE_CACHE_SIZE: int = Field(
        default=128, description="LRU cache size for function signature introspection"
    )

    # ========================================================================
    # DEPRECATED SETTINGS - Use STORAGE_* settings above instead
    # ========================================================================
    # The following settings are kept for backward compatibility only.
    # New code should use STORAGE_ENDPOINT, STORAGE_ACCESS_KEY, STORAGE_SECRET_KEY, etc.
    #
    # Migration guide:
    # - STORAGE_TYPE -> STORAGE_BACKEND
    # - AWS_ACCESS_KEY_ID -> STORAGE_ACCESS_KEY
    # - AWS_SECRET_ACCESS_KEY -> STORAGE_SECRET_KEY
    # - AWS_REGION -> STORAGE_REGION
    # - S3_ENDPOINT_URL / AWS_S3_ENDPOINT_URL -> STORAGE_ENDPOINT
    # ========================================================================

    # Deprecated: Use STORAGE_ACCESS_KEY instead
    AWS_ACCESS_KEY_ID: str | None = None
    # Deprecated: Use STORAGE_SECRET_KEY instead
    AWS_SECRET_ACCESS_KEY: str | None = None
    # Deprecated: Use STORAGE_REGION instead
    AWS_REGION: str = "us-east-1"

    # Email Configuration (Optional)
    EMAIL_ENABLED: bool = False
    EMAIL_FROM_NAME: str = "Pattern Stack"
    EMAIL_FROM_EMAIL: str = "noreply@pattern-stack.dev"

    # SMTP Configuration
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_USE_TLS: bool = True

    # Monitoring & Observability
    SENTRY_DSN: str | None = Field(
        default=None, description="Sentry DSN for error tracking"
    )
    METRICS_ENABLED: bool = Field(
        default=False, description="Enable metrics collection"
    )
    HEALTH_CHECK_PATH: str = "/health"
    METRICS_PATH: str = "/metrics"

    # Background Jobs (Optional)
    CELERY_BROKER_URL: str | None = Field(
        default=None, description="Celery broker URL (Redis/RabbitMQ)"
    )
    CELERY_RESULT_BACKEND: str | None = Field(
        default=None, description="Celery result backend URL"
    )

    # External Service Integrations
    # Note: External service tokens should be added in dedicated integration PRs

    # Testing Configuration
    TESTING_SKIP_AUTH: bool = Field(
        default=False, description="Skip authentication in tests"
    )
    TESTING_FIXTURES_PATH: Path = Field(default=Path("./tests/fixtures"))

    # Typed JSON validation configuration
    TYPED_JSON_VALIDATION_MODE: Literal["strict", "normal", "off"] = Field(
        default="normal",
        description=(
            "Validation mode for typed JSON fields: strict|normal|off. "
            "Controls Pydantic assignment validation and extras behavior."
        ),
    )
    # Back-compat boolean toggle; if set, maps to normal/off
    TYPED_JSON_VALIDATE_ASSIGNMENT: bool | None = Field(
        default=None,
        description=(
            "Legacy toggle: when set, overrides validation mode to normal (true) "
            "or off (false)."
        ),
    )

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is supported by Python logging."""
        valid_levels = ["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG", "NOTSET"]
        if v.upper() not in valid_levels:
            raise ValueError(f"LOG_LEVEL must be one of: {', '.join(valid_levels)}")
        return v.upper()

    @field_validator("DATABASE_URL", "TEST_DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Validate database URL format."""
        if not v or not v.startswith(("postgresql", "sqlite", "mysql")):
            raise ValueError(
                "Database URL must start with postgresql, sqlite, or mysql"
            )
        return v

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Set appropriate defaults based on environment."""
        return v.lower()

    def get_cors_allow_origins(self) -> list[str]:
        """Get CORS origins as a list."""
        if not self.CORS_ALLOW_ORIGINS:
            return ["*"]
        return [
            origin.strip()
            for origin in self.CORS_ALLOW_ORIGINS.split(",")
            if origin.strip()
        ]

    @field_validator("PASSWORD_BCRYPT_ROUNDS")
    @classmethod
    def validate_bcrypt_rounds(cls, v: int) -> int:
        """Validate bcrypt rounds are within reasonable range."""
        if not 4 <= v <= 20:
            raise ValueError("PASSWORD_BCRYPT_ROUNDS must be between 4 and 20")
        return v

    def get_database_url(self, async_db: bool = True) -> str:
        """Get appropriate database URL based on context."""
        if self.ENVIRONMENT == "testing":
            return self.TEST_DATABASE_URL if async_db else self.SYNC_TEST_DATABASE_URL
        return self.DATABASE_URL

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT == "production"

    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.ENVIRONMENT == "development"

    def is_testing(self) -> bool:
        """Check if running in testing environment."""
        return self.ENVIRONMENT == "testing"

    def get_log_config(self) -> dict[str, Any]:
        """Get logging configuration dict."""
        return {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "[%(asctime)s] %(levelname)s in %(module)s: %(message)s",
                },
                "detailed": {
                    "format": (
                        "[%(asctime)s] %(levelname)s in %(name)s "
                        "[%(pathname)s:%(lineno)d]: %(message)s"
                    ),
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "level": self.LOG_LEVEL,
                    "formatter": "detailed" if self.DEBUG else "default",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {
                "level": self.LOG_LEVEL,
                "handlers": ["console"],
            },
        }

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "validate_assignment": True,
        "extra": "allow",  # Allow extra env vars for compatibility
    }


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
