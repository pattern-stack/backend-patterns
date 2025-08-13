"""Database dependencies for FastAPI."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import get_session_manager


async def get_db(database_url: str | None = None) -> AsyncGenerator[AsyncSession, None]:
    """Database session dependency for FastAPI.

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


# Type alias for dependency injection
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
