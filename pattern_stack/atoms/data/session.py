"""Session management stub for testing infrastructure."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Stub get_db dependency."""
    yield None  # type: ignore[misc]
