"""Database engine and connection setup with async PostgreSQL support.

Common Usage Patterns:

    # Basic setup in FastAPI app
    from pattern_stack.atoms.data import setup_database, shutdown_database

    @app.on_event("startup")
    async def startup():
        await setup_database()

    @app.on_event("shutdown")
    async def shutdown():
        await shutdown_database()

    # Health check endpoint
    from pattern_stack.atoms.data import check_database_health

    @app.get("/health")
    async def health_check():
        db_healthy = await check_database_health()
        return {"database": "healthy" if db_healthy else "unhealthy"}

    # Using sessions in endpoints
    from pattern_stack.atoms.data import get_db
    from sqlalchemy.ext.asyncio import AsyncSession
    from fastapi import Depends

    @app.get("/users/{user_id}")
    async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
"""

import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    create_async_engine,
)

from pattern_stack.atoms.config.settings import get_settings

logger = logging.getLogger(__name__)


class DatabaseEngine:
    """Manages the database engine lifecycle with connection pooling."""

    def __init__(self) -> None:
        """Initialize database engine configuration."""
        self._engine: AsyncEngine | None = None
        self._connection_retries = 3
        self._retry_delay = 1.0

    def create_engine(self) -> AsyncEngine:
        """Create the async database engine with connection pooling.

        Returns:
            AsyncEngine: Configured async engine instance
        """
        if self._engine is None:
            settings = get_settings()
            db_url = str(settings.DATABASE_URL)

            # SQLite doesn't support pool settings
            if "sqlite" in db_url:
                from sqlalchemy.pool import StaticPool
                self._engine = create_async_engine(
                    db_url,
                    connect_args={"check_same_thread": False},
                    poolclass=StaticPool,
                    echo=settings.DATABASE_ECHO or settings.DEBUG,
                    future=True,
                )
                logger.info("Created SQLite engine for testing")
            else:
                # PostgreSQL with connection pooling
                self._engine = create_async_engine(
                    db_url,
                    pool_size=settings.DATABASE_POOL_SIZE,
                    max_overflow=settings.DATABASE_MAX_OVERFLOW,
                    pool_timeout=settings.DATABASE_POOL_SIZE * 3,  # 30 seconds default
                    pool_recycle=1800,  # 30 minutes
                    echo=settings.DATABASE_ECHO or settings.DEBUG,
                    future=True,
                )
                logger.info(
                    f"Created database engine with pool_size={settings.DATABASE_POOL_SIZE}, "
                    f"max_overflow={settings.DATABASE_MAX_OVERFLOW}"
                )
        return self._engine

    async def connect_with_retry(self) -> None:
        """Connect to database with exponential backoff retry logic."""
        engine = self.create_engine()

        for attempt in range(self._connection_retries):
            try:
                async with engine.connect() as conn:
                    await conn.execute(text("SELECT 1"))
                logger.info("Database connection successful")
                return
            except Exception as e:
                if attempt == self._connection_retries - 1:
                    logger.error(
                        f"Failed to connect to database after {self._connection_retries} attempts"
                    )
                    raise

                wait_time = self._retry_delay * (2**attempt)
                logger.warning(
                    f"Database connection attempt {attempt + 1} failed: {e}. "
                    f"Retrying in {wait_time}s..."
                )
                await asyncio.sleep(wait_time)

    async def dispose(self) -> None:
        """Dispose of the engine and close all connections."""
        if self._engine:
            await self._engine.dispose()
            logger.info("Database engine disposed")
            self._engine = None

    async def health_check(self) -> bool:
        """Check if database connection is healthy.

        Returns:
            bool: True if connection is healthy, False otherwise
        """
        try:
            async with self.create_engine().connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.warning(f"Database health check failed: {e}")
            return False

    @asynccontextmanager
    async def lifespan(self) -> AsyncGenerator[AsyncEngine, None]:
        """Context manager for engine lifecycle management.

        Yields:
            AsyncEngine: The configured engine instance
        """
        try:
            await self.connect_with_retry()
            yield self.create_engine()
        finally:
            await self.dispose()


# Global database engine instance
_db_engine = DatabaseEngine()


def get_engine() -> AsyncEngine:
    """Get the global database engine instance.

    Returns:
        AsyncEngine: The configured engine instance
    """
    return _db_engine.create_engine()


async def setup_database() -> None:
    """Initialize the database connection."""
    await _db_engine.connect_with_retry()


async def shutdown_database() -> None:
    """Shutdown database connections gracefully."""
    await _db_engine.dispose()


async def check_database_health() -> bool:
    """Check if the database connection is healthy.

    Returns:
        bool: True if healthy, False otherwise

    Example:
        if not await check_database_health():
            logger.error("Database is not responding")
    """
    return await _db_engine.health_check()
