"""Database session management for Pattern Stack.

This module provides async session management, dependency injection,
and transaction handling for FastAPI applications using SQLAlchemy.
"""

import threading
import types
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from functools import wraps
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from pattern_stack.atoms.data.database import DatabaseConfig, get_database_manager


class SessionConfig:
    """Configuration for database sessions.

    This class encapsulates session-specific configuration options
    like autoflush, autocommit, and transaction isolation levels.
    """

    def __init__(
        self,
        autoflush: bool = True,
        autocommit: bool = False,
        expire_on_commit: bool = False,
        isolation_level: str | None = None,
    ) -> None:
        """Initialize session configuration.

        Args:
            autoflush: Whether to automatically flush before queries
            autocommit: Whether to automatically commit transactions
            expire_on_commit: Whether to expire objects after commit
            isolation_level: SQL isolation level for transactions
        """
        self.autoflush = autoflush
        self.autocommit = autocommit
        self.expire_on_commit = expire_on_commit
        self.isolation_level = isolation_level

    def to_sessionmaker_kwargs(self) -> dict[str, Any]:
        """Convert configuration to sessionmaker kwargs."""
        kwargs: dict[str, Any] = {
            "autoflush": self.autoflush,
            "autocommit": self.autocommit,
            "expire_on_commit": self.expire_on_commit,
        }

        # Only include isolation_level if it's not None
        if self.isolation_level is not None:
            kwargs["isolation_level"] = self.isolation_level

        return kwargs


class AsyncSessionManager:
    """Manages async database sessions with proper lifecycle handling.

    This class provides session creation, transaction management,
    and resource cleanup for async database operations.
    """

    def __init__(
        self, engine: AsyncEngine, config: SessionConfig | None = None
    ) -> None:
        """Initialize session manager.

        Args:
            engine: Async database engine
            config: Session configuration (uses defaults if None)
        """
        self.engine = engine
        self.config = config or SessionConfig()
        self._session_maker = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            **self.config.to_sessionmaker_kwargs(),
        )

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session with automatic cleanup.

        Yields:
            AsyncSession: Database session

        Example:
            async with session_manager.get_session() as session:
                # Use session for database operations
                result = await session.execute(select(Model))
        """
        async with self._session_maker() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def __aenter__(self) -> "AsyncSessionManager":
        """Async context manager entry."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        """Async context manager exit."""
        self.close()

    def close(self) -> None:
        """Close the session manager (cleanup resources if needed)."""
        # Session maker doesn't need explicit cleanup


class TransactionManager:
    """Manages database transactions with automatic commit/rollback.

    This class provides transaction boundaries with proper error handling
    and supports nested transactions through savepoints.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize transaction manager.

        Args:
            session: Database session to manage transactions for
        """
        self.session = session
        self._committed = False
        self._rolled_back = False

    async def commit(self) -> None:
        """Commit the current transaction."""
        if not self._rolled_back:
            await self.session.commit()
            self._committed = True

    async def rollback(self) -> None:
        """Rollback the current transaction."""
        if not self._committed:
            await self.session.rollback()
            self._rolled_back = True

    async def __aenter__(self) -> "TransactionManager":
        """Async context manager entry."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        """Async context manager exit with automatic commit/rollback."""
        if exc_type is not None:
            # Exception occurred, rollback
            if not self._rolled_back:
                await self.rollback()
        else:
            # No exception, commit if not already committed or rolled back
            if not self._committed and not self._rolled_back:
                await self.commit()


# Global session manager cache with thread safety
_session_managers: dict[str, AsyncSessionManager] = {}
_session_manager_lock = threading.Lock()


def reset_session_managers() -> None:
    """Reset the session manager cache.

    This function clears the global session manager cache, forcing fresh
    session manager instances to be created. This is primarily useful for
    testing to ensure proper isolation between tests and avoid event loop
    binding issues.

    Warning:
        This should only be called in test scenarios. Calling this in
        production code may lead to connection pool exhaustion and
        performance degradation.
    """
    global _session_managers
    with _session_manager_lock:
        _session_managers.clear()


def get_session_manager(
    database_url: str, config: DatabaseConfig | None = None
) -> AsyncSessionManager:
    """Get or create a session manager for the given database URL.

    Args:
        database_url: Database connection URL
        config: Database configuration

    Returns:
        Session manager instance

    Raises:
        RuntimeError: If called from within an async context without proper setup
    """
    with _session_manager_lock:
        if database_url not in _session_managers:
            db_manager = get_database_manager(database_url, config)

            # Create session manager synchronously to avoid event loop issues
            # This requires the database manager to support sync engine creation
            db_manager.get_sync_engine()  # Ensure sync engine is created

            # Create async engine from sync engine for session manager
            # We'll need to defer async engine creation until first use
            class DeferredAsyncSessionManager(AsyncSessionManager):
                def __init__(
                    self, db_manager: Any, config: SessionConfig | None = None
                ):
                    self._db_manager = db_manager
                    self._config = config or SessionConfig()
                    self._engine: AsyncEngine | None = None
                    self._session_maker: Any = None
                    self._loop_id: int | None = None

                async def _ensure_engine(self) -> AsyncEngine:
                    import asyncio

                    # Get current event loop ID
                    try:
                        current_loop = asyncio.get_running_loop()
                        current_loop_id = id(current_loop)
                    except RuntimeError:
                        # No running loop, create engine normally
                        current_loop_id = None

                    # Recreate engine if loop changed or engine doesn't exist
                    if self._engine is None or self._loop_id != current_loop_id:
                        # Dispose old engine if it exists and loop changed
                        if (
                            self._engine is not None
                            and self._loop_id != current_loop_id
                        ):
                            await self._engine.dispose()

                        self._engine = await self._db_manager.get_engine()
                        self._session_maker = async_sessionmaker(
                            bind=self._engine,
                            class_=AsyncSession,
                            **self._config.to_sessionmaker_kwargs(),
                        )
                        self._loop_id = current_loop_id

                    return self._engine

                @asynccontextmanager
                async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
                    await self._ensure_engine()
                    async with self._session_maker() as session:
                        try:
                            yield session
                        except Exception:
                            await session.rollback()
                            raise
                        finally:
                            await session.close()

            session_manager = DeferredAsyncSessionManager(db_manager, SessionConfig())
            _session_managers[database_url] = session_manager

        return _session_managers[database_url]


async def get_db(database_url: str | None = None) -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database sessions.

    This function provides database sessions for FastAPI route handlers
    and other dependency injection scenarios.

    Args:
        database_url: Optional database URL, falls back to environment variable

    Yields:
        AsyncSession: Database session

    Raises:
        ValueError: If no database URL is provided and DATABASE_URL env var is missing

    Example:
        @app.get("/users/")
        async def get_users(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(User))
            return result.scalars().all()
    """
    from os import getenv

    if database_url is None:
        database_url = getenv("DATABASE_URL")
        if database_url is None:
            raise ValueError(
                "No database URL provided. Set DATABASE_URL environment variable "
                "or pass database_url parameter."
            )

    session_manager = get_session_manager(database_url)

    async with session_manager.get_session() as session:
        yield session


async def get_db_read() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for read-only database sessions.

    This dependency can be used for read operations and may
    connect to read replicas for better performance.

    Yields:
        AsyncSession: Read-only database session
    """
    # For now, delegate to get_db - could be enhanced with read replica support
    async for session in get_db():
        yield session


async def get_db_write() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for write database sessions.

    This dependency ensures connections go to the primary database
    for write operations.

    Yields:
        AsyncSession: Write-enabled database session
    """
    # For now, delegate to get_db - could be enhanced with write-specific config
    async for session in get_db():
        yield session


def session_dependency(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to inject database session into functions.

    This decorator can be used to automatically inject database sessions
    into functions that need database access.

    Args:
        func: Function to decorate

    Returns:
        Decorated function with session injection

    Example:
        @session_dependency
        async def create_user(db: AsyncSession, name: str) -> User:
            user = User(name=name)
            db.add(user)
            await db.commit()
            return user
    """

    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        # If 'db' is already provided in kwargs, use it
        if "db" in kwargs:
            return await func(*args, **kwargs)

        # Otherwise, inject a database session
        async for session in get_db():
            kwargs["db"] = session
            return await func(*args, **kwargs)

        # This should never be reached, but explicit return for mypy
        raise RuntimeError("Failed to acquire database session")

    return wrapper
