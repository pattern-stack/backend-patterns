"""Database test fixtures for atoms/data tests."""

import os
from collections.abc import AsyncGenerator
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.session import AsyncSessionManager, SessionConfig

# Check if we should use SQLite (for fast local testing)
USE_SQLITE = os.getenv("TEST_DB", "postgresql").lower() == "sqlite"

if not USE_SQLITE:
    # Import PostgreSQL fixtures when using PostgreSQL (default)
    pass


@pytest.fixture
def database_url(request) -> str:
    """Provide a test database URL."""
    if USE_SQLITE:
        # Use in-memory SQLite for fast testing
        return "sqlite+aiosqlite:///:memory:"
    # Use PostgreSQL from testcontainers
    container = request.getfixturevalue("postgres_container")
    url = container.get_connection_url()
    # Convert to asyncpg URL
    return url.replace("postgresql://", "postgresql+asyncpg://")


def _sqlite_datetime_to_utc(value):
    """Convert SQLite datetime to UTC timezone-aware datetime."""
    if value is not None and isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


@pytest_asyncio.fixture
async def db(database_url: str) -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session for testing."""
    # Create async engine
    engine = create_async_engine(
        database_url,
        echo=False,
        pool_pre_ping=True,
    )

    # Add event listener to handle timezone issues with SQLite
    @event.listens_for(engine.sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        # Enable foreign key constraints
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session manager
    session_manager = AsyncSessionManager(engine, SessionConfig())

    # Provide session
    async with session_manager.get_session() as session:
        yield session

    # Clean up
    await engine.dispose()
