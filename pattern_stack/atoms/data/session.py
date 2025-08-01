"""Async session management for dependency injection."""

import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from pattern_stack.atoms.data.database import get_engine

logger = logging.getLogger(__name__)


def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Get or create the async session factory.

    This is a function to avoid creating the engine at import time.
    """
    return async_sessionmaker(
        bind=get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,  # Prevent lazy loading issues
        autocommit=False,  # Explicit commits only
        autoflush=False,  # Explicit flushes only
    )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for FastAPI to get database session.

    This function creates a new session for each request and ensures
    proper cleanup with automatic rollback on exceptions.

    Yields:
        AsyncSession: Database session for the request

    Example:
        @router.post("/users")
        async def create_user(
            user: UserCreate,
            db: AsyncSession = Depends(get_db)
        ):
            # Use the session
            db.add(new_user)
            await db.commit()  # Explicit commit required
    """
    async with _get_session_factory()() as session:
        try:
            yield session
            # If we get here without an exception, the request handler
            # is responsible for committing if needed
        except Exception:
            # Rollback on any exception
            await session.rollback()
            logger.warning("Database session rolled back due to exception")
            raise
        finally:
            # Session is automatically closed by the context manager
            pass


async def create_session() -> AsyncSession:
    """Create a standalone database session.

    This is useful for background tasks or non-FastAPI contexts.
    Remember to close the session when done.

    Returns:
        AsyncSession: A new database session

    Example:
        async def background_task():
            session = await create_session()
            try:
                # Do work
                await session.commit()
            finally:
                await session.close()
    """
    return _get_session_factory()()
