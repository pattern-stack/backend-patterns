"""Database configuration settings."""

from functools import lru_cache
from typing import Any

from pydantic import BaseModel, Field, field_validator

from pattern_stack.atoms.config.settings import settings


class DatabaseConfig(BaseModel):
    """Database configuration with connection parameters."""

    # Connection settings
    url: str = Field(description="Database connection URL")
    echo: bool = Field(default=False, description="Enable SQL query logging")

    # Connection pool settings
    pool_size: int = Field(
        default=10, description="Number of connections to maintain in pool"
    )
    max_overflow: int = Field(default=20, description="Maximum overflow connections")
    pool_timeout: int = Field(
        default=30, description="Timeout for getting connection from pool"
    )
    pool_recycle: int = Field(
        default=3600, description="Time to recycle connections (seconds)"
    )
    pool_pre_ping: bool = Field(
        default=True, description="Enable connection health checks"
    )

    # Query settings
    query_timeout: int = Field(
        default=30, description="Default query timeout in seconds"
    )
    isolation_level: str | None = Field(
        default=None, description="Transaction isolation level"
    )

    # Migration settings
    migration_timeout: int = Field(
        default=300, description="Migration timeout in seconds"
    )
    migration_lock_timeout: int = Field(
        default=60, description="Migration lock timeout in seconds"
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate database URL format."""
        if not v:
            raise ValueError("Database URL cannot be empty")

        supported_schemes = [
            "postgresql",
            "postgresql+asyncpg",
            "sqlite",
            "sqlite+aiosqlite",
            "mysql",
            "mysql+aiomysql",
        ]
        if not any(v.startswith(scheme) for scheme in supported_schemes):
            raise ValueError(
                f"Unsupported database scheme. Supported: {', '.join(supported_schemes)}"
            )

        return v

    @field_validator("pool_size")
    @classmethod
    def validate_pool_size(cls, v: int) -> int:
        """Validate pool size is reasonable."""
        if v < 1:
            raise ValueError("Pool size must be at least 1")
        if v > 100:
            raise ValueError("Pool size should not exceed 100")
        return v

    @field_validator("max_overflow")
    @classmethod
    def validate_max_overflow(cls, v: int) -> int:
        """Validate max overflow is reasonable."""
        if v < 0:
            raise ValueError("Max overflow cannot be negative")
        if v > 200:
            raise ValueError("Max overflow should not exceed 200")
        return v

    @field_validator("isolation_level")
    @classmethod
    def validate_isolation_level(cls, v: str | None) -> str | None:
        """Validate isolation level if provided."""
        if v is None:
            return v

        valid_levels = [
            "READ_UNCOMMITTED",
            "READ_COMMITTED",
            "REPEATABLE_READ",
            "SERIALIZABLE",
            "AUTOCOMMIT",
        ]

        if v.upper() not in valid_levels:
            raise ValueError(
                f"Invalid isolation level. Valid options: {', '.join(valid_levels)}"
            )

        return v.upper()

    def get_engine_kwargs(self) -> dict[str, Any]:
        """Get SQLAlchemy engine configuration kwargs."""
        engine_kwargs = {
            "echo": self.echo,
            "pool_size": self.pool_size,
            "max_overflow": self.max_overflow,
            "pool_timeout": self.pool_timeout,
            "pool_recycle": self.pool_recycle,
            "pool_pre_ping": self.pool_pre_ping,
        }

        # Add isolation level if specified
        if self.isolation_level:
            engine_kwargs["isolation_level"] = self.isolation_level  # type: ignore[assignment]

        # SQLite specific configurations
        if self.is_sqlite():
            engine_kwargs.pop("pool_size", None)
            engine_kwargs.pop("max_overflow", None)
            engine_kwargs.pop("pool_timeout", None)
            engine_kwargs.pop("pool_recycle", None)
            engine_kwargs.pop("pool_pre_ping", None)

            # Use StaticPool for in-memory SQLite databases
            if ":memory:" in self.url:
                from sqlalchemy.pool import StaticPool

                engine_kwargs["poolclass"] = StaticPool  # type: ignore[assignment]
                engine_kwargs["connect_args"] = {"check_same_thread": False}  # type: ignore[assignment]

        return engine_kwargs

    def get_async_engine_kwargs(self) -> dict[str, Any]:
        """Get async SQLAlchemy engine configuration kwargs."""
        return self.get_engine_kwargs()

    def is_sqlite(self) -> bool:
        """Check if this is a SQLite database."""
        return self.url.startswith("sqlite")

    def is_postgresql(self) -> bool:
        """Check if this is a PostgreSQL database."""
        return self.url.startswith("postgresql")

    def is_mysql(self) -> bool:
        """Check if this is a MySQL database."""
        return self.url.startswith("mysql")

    def is_async(self) -> bool:
        """Check if this database URL is configured for async operations."""
        async_indicators = ["+asyncpg", "+aiosqlite", "+aiomysql"]
        return any(indicator in self.url for indicator in async_indicators)

    def get_sync_url(self) -> str:
        """Get synchronous version of the database URL."""
        if not self.is_async():
            return self.url

        # Convert async drivers to sync equivalents
        sync_url = self.url
        sync_url = sync_url.replace("+asyncpg", "")
        sync_url = sync_url.replace("+aiosqlite", "")
        return sync_url.replace("+aiomysql", "")

    def get_database_name(self) -> str | None:
        """Extract database name from URL."""
        try:
            if self.is_sqlite():
                if ":memory:" in self.url:
                    return ":memory:"
                # Extract filename from SQLite path
                parts = self.url.split("/")
                if parts:
                    return parts[-1]
            else:
                # For PostgreSQL/MySQL, parse the URL manually
                # Format: scheme://user:pass@host:port/database
                if "/" in self.url:
                    # Split by last '/' to get database name
                    parts = self.url.split("/")
                    if len(parts) > 3:  # scheme://host/database has at least 4 parts
                        database_part = parts[-1]
                        # Remove query parameters if present
                        if "?" in database_part:
                            database_part = database_part.split("?")[0]
                        return database_part if database_part else None
        except Exception:
            pass
        return None

    model_config = {"validate_assignment": True}


class _TestingDatabaseConfig(DatabaseConfig):
    """Test-specific database configuration."""

    # Override defaults for testing
    echo: bool = Field(
        default=False, description="SQL logging disabled by default in tests"
    )
    pool_size: int = Field(default=1, description="Minimal pool size for tests")
    max_overflow: int = Field(default=0, description="No overflow connections in tests")
    pool_timeout: int = Field(default=5, description="Short timeout for tests")

    def get_engine_kwargs(self) -> dict[str, Any]:
        """Get test-specific engine configuration."""
        kwargs = super().get_engine_kwargs()

        # Force StaticPool for in-memory databases in tests
        if ":memory:" in self.url:
            from sqlalchemy.pool import StaticPool

            kwargs["poolclass"] = StaticPool
            kwargs["connect_args"] = {"check_same_thread": False}

        return kwargs


# Alias to avoid pytest collection warnings
TestingDatabaseConfig = _TestingDatabaseConfig


def get_database_config(for_testing: bool = False) -> DatabaseConfig:
    """Get database configuration based on environment."""
    if for_testing or settings.is_testing():
        return TestingDatabaseConfig(
            url=settings.get_database_url(async_db=True),
            echo=settings.TEST_DB_ECHO if hasattr(settings, "TEST_DB_ECHO") else False,
        )

    return DatabaseConfig(
        url=settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
        pool_timeout=settings.DATABASE_POOL_TIMEOUT,
        pool_recycle=settings.DATABASE_POOL_RECYCLE,
    )


def get_sync_database_config(for_testing: bool = False) -> DatabaseConfig:
    """Get synchronous database configuration."""
    config = get_database_config(for_testing)

    if for_testing or settings.is_testing():
        config.url = settings.get_database_url(async_db=False)
    else:
        # Convert async URL to sync
        config.url = config.get_sync_url()

    return config


@lru_cache
def get_cached_database_config() -> DatabaseConfig:
    """Get cached database configuration."""
    return get_database_config()


@lru_cache
def get_cached_test_database_config() -> DatabaseConfig:
    """Get cached test database configuration."""
    return get_database_config(for_testing=True)
