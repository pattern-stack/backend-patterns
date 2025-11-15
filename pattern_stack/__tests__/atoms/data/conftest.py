"""Database test fixtures for atoms/data tests."""

import os
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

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
    from pattern_stack.testing.fixtures.database import db as standard_db
    from pattern_stack.testing.fixtures.postgres import postgres_container  # noqa: F401
else:
    # For SQLite, we need a custom db fixture
    standard_db = None  # type: ignore[assignment]


@pytest.fixture
def database_url(request: pytest.FixtureRequest) -> str:
    """Provide a test database URL."""
    if USE_SQLITE:
        # Use in-memory SQLite for fast testing
        return "sqlite+aiosqlite:///:memory:"
    # Check if TEST_DATABASE_URL is set (for pre-installed PostgreSQL)
    env_url = os.getenv("TEST_DATABASE_URL")
    if env_url:
        # For parallel tests, use worker-specific database
        worker_id = os.getenv("PYTEST_XDIST_WORKER", "master")
        if worker_id != "master":
            # Replace database name with worker-specific one for isolation
            env_url = env_url.rsplit("/", 1)[0] + f"/pattern_stack_{worker_id}"
        return env_url
    # Use PostgreSQL from testcontainers
    container = request.getfixturevalue("postgres_container")
    url: str = container.get_connection_url()
    # Convert to asyncpg URL - handle both possible formats
    if "postgresql+psycopg2://" in url:
        return url.replace("postgresql+psycopg2://", "postgresql+asyncpg://")
    return url.replace("postgresql://", "postgresql+asyncpg://")


def _sqlite_datetime_to_utc(value: datetime | None) -> datetime | None:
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
    if USE_SQLITE:

        @event.listens_for(engine.sync_engine, "connect")
        def set_sqlite_pragma(dbapi_connection: Any, connection_record: Any) -> None:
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

    # Clean up - drop all tables to ensure isolation between tests
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()
