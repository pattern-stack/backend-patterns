"""Database engine and connection management for Pattern Stack.

This module provides database connection management, engine configuration,
and connection pooling functionality with support for read replicas and
high-performance async operations.
"""

import os
import types
from typing import Any, Optional

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.engine.url import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""


class DatabaseConfig:
    """Configuration class for database connection settings.

    This class encapsulates all database connection parameters including
    connection pooling, timeouts, and debugging options.
    """

    def __init__(
        self,
        pool_size: int = 10,
        max_overflow: int = 20,
        pool_timeout: int = 30,
        pool_recycle: int = 3600,
        echo: bool = False,
        echo_pool: bool = False,
    ) -> None:
        """Initialize database configuration.

        Args:
            pool_size: Number of connections to maintain in the pool
            max_overflow: Maximum number of connections beyond pool_size
            pool_timeout: Timeout in seconds for getting connection from pool
            pool_recycle: Time in seconds to recycle connections
            echo: Whether to echo SQL statements
            echo_pool: Whether to echo connection pool events
        """
        if pool_size <= 0:
            raise ValueError("pool_size must be positive")
        if max_overflow < 0:
            raise ValueError("max_overflow must be non-negative")
        if pool_timeout <= 0:
            raise ValueError("pool_timeout must be positive")

        self.pool_size = pool_size
        self.max_overflow = max_overflow
        self.pool_timeout = pool_timeout
        self.pool_recycle = pool_recycle
        self.echo = echo
        self.echo_pool = echo_pool

    def to_engine_kwargs(self) -> dict[str, Any]:
        """Convert configuration to engine kwargs."""
        return {
            "pool_size": self.pool_size,
            "max_overflow": self.max_overflow,
            "pool_timeout": self.pool_timeout,
            "pool_recycle": self.pool_recycle,
            "echo": self.echo,
            "echo_pool": self.echo_pool,
        }

    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        """Create configuration from environment variables."""
        return cls(
            pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
            max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "20")),
            pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")),
            pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "3600")),
            echo=os.getenv("DB_ECHO", "false").lower() == "true",
            echo_pool=os.getenv("DB_ECHO_POOL", "false").lower() == "true",
        )


class DatabaseManager:
    """Manages database engine lifecycle and connections.

    This class provides async database engine management with proper
    connection pooling and resource cleanup.
    """

    def __init__(self, url: str, config: DatabaseConfig | None = None) -> None:
        """Initialize database manager.

        Args:
            url: Database connection URL
            config: Database configuration (uses defaults if None)
        """
        self.url = url
        self.config = config or DatabaseConfig()
        self._engine: AsyncEngine | None = None
        self._sync_engine: Engine | None = None

    async def get_engine(self) -> AsyncEngine:
        """Get or create the async database engine."""
        if self._engine is None:
            self._engine = create_async_engine_with_config(self.url, self.config)
        return self._engine

    def get_sync_engine(self) -> Engine:
        """Get or create the sync database engine."""
        if self._sync_engine is None:
            # Convert async URL to sync for sync engine using proper URL parsing
            url_obj = make_url(self.url)

            # Convert async drivers to sync equivalents
            if url_obj.drivername.endswith("+asyncpg"):
                sync_drivername = url_obj.drivername.replace("+asyncpg", "+psycopg2")
            elif url_obj.drivername.endswith("+aiomysql"):
                sync_drivername = url_obj.drivername.replace("+aiomysql", "+pymysql")
            elif url_obj.drivername.endswith("+aiosqlite"):
                sync_drivername = url_obj.drivername.replace("+aiosqlite", "")
            else:
                # Assume it's already a sync driver
                sync_drivername = url_obj.drivername

            sync_url = url_obj.set(drivername=sync_drivername)
            self._sync_engine = create_sync_engine_with_config(
                str(sync_url), self.config
            )
        return self._sync_engine

    async def close(self) -> None:
        """Close and dispose of database engines."""
        if self._engine:
            await self._engine.dispose()
            self._engine = None

        if self._sync_engine:
            self._sync_engine.dispose()
            self._sync_engine = None

    async def __aenter__(self) -> "DatabaseManager":
        """Async context manager entry."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        """Async context manager exit."""
        await self.close()


class ReadReplicaManager:
    """Manages read replica connections with load balancing.

    This class provides read/write splitting with round-robin load balancing
    across read replicas for improved performance.
    """

    def __init__(
        self,
        primary_url: str,
        replica_urls: list[str],
        config: DatabaseConfig | None = None,
    ) -> None:
        """Initialize read replica manager.

        Args:
            primary_url: Primary database URL for writes
            replica_urls: List of read replica URLs
            config: Database configuration
        """
        self.primary_url = primary_url
        self.replica_urls = replica_urls
        self.config = config or DatabaseConfig()

        self._primary_manager = DatabaseManager(primary_url, config)
        self._replica_managers = [DatabaseManager(url, config) for url in replica_urls]
        self._replica_index = 0

    def _select_replica_url(self) -> str:
        """Select a replica URL using round-robin load balancing."""
        if not self.replica_urls:
            return self.primary_url

        url = self.replica_urls[self._replica_index]
        self._replica_index = (self._replica_index + 1) % len(self.replica_urls)
        return url

    async def get_read_engine(self) -> AsyncEngine:
        """Get an engine for read operations (from replica if available)."""
        if not self._replica_managers:
            return await self._primary_manager.get_engine()

        # Round-robin through replicas
        replica_manager = self._replica_managers[
            self._replica_index % len(self._replica_managers)
        ]
        self._replica_index += 1
        return await replica_manager.get_engine()

    async def get_write_engine(self) -> AsyncEngine:
        """Get an engine for write operations (always primary)."""
        return await self._primary_manager.get_engine()

    async def close(self) -> None:
        """Close all database connections."""
        await self._primary_manager.close()
        for manager in self._replica_managers:
            await manager.close()


class DatabaseEngine:
    """Singleton database engine manager for global access."""

    _instance: Optional["DatabaseEngine"] = None
    _manager: DatabaseManager | None = None

    def __new__(cls) -> "DatabaseEngine":
        """Ensure singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._engine = None
        return cls._instance

    def reset(self) -> None:
        """Reset the database engine instance."""
        self._manager = None
        self._engine = None

    def set_manager(self, manager: DatabaseManager) -> None:
        """Set the database manager."""
        self._manager = manager

    def get_manager(self) -> DatabaseManager | None:
        """Get the current database manager."""
        return self._manager


def create_async_engine_with_config(url: str, config: DatabaseConfig) -> AsyncEngine:
    """Create an async engine with the given configuration.

    Args:
        url: Database connection URL
        config: Database configuration

    Returns:
        Configured async database engine
    """
    kwargs = config.to_engine_kwargs()

    # SQLite doesn't support these pooling parameters
    if "sqlite" in url:
        for param in ["pool_size", "max_overflow", "pool_timeout", "pool_recycle"]:
            kwargs.pop(param, None)

    return create_async_engine(url, **kwargs)


def create_sync_engine_with_config(url: str, config: DatabaseConfig) -> Engine:
    """Create a sync engine with the given configuration.

    Args:
        url: Database connection URL
        config: Database configuration

    Returns:
        Configured sync database engine
    """
    kwargs = config.to_engine_kwargs()

    # SQLite doesn't support these pooling parameters
    if "sqlite" in url:
        for param in ["pool_size", "max_overflow", "pool_timeout", "pool_recycle"]:
            kwargs.pop(param, None)

    return create_engine(url, **kwargs)


# Global database engine instance
_db_engine = DatabaseEngine()


def get_database_manager(
    url: str, config: DatabaseConfig | None = None
) -> DatabaseManager:
    """Get or create a global database manager.

    Args:
        url: Database connection URL
        config: Database configuration

    Returns:
        Database manager instance
    """
    current_manager = _db_engine.get_manager()

    # Create new manager if none exists or URL changed
    if current_manager is None or current_manager.url != url:
        manager = DatabaseManager(url, config)
        _db_engine.set_manager(manager)
        return manager

    return current_manager
