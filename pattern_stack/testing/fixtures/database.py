"""Core database fixtures for Pattern Stack testing.

This module provides the main database fixtures used across Pattern Stack
applications with different scopes for different testing needs.
"""

import asyncio
from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool
from testcontainers.postgres import PostgresContainer

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.session import get_db


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def postgres_container() -> Generator[PostgresContainer, None, None]:
    """Create a PostgreSQL container for the test session."""
    postgres = PostgresContainer(
        image="postgres:15-alpine",
        username="test_user",
        password="test_pass",
        dbname="test_db",
        driver="asyncpg",
    )
    postgres.start()

    # Wait for container to be ready using built-in health check
    postgres.get_connection_url()  # This blocks until container is ready

    yield postgres

    postgres.stop()


@pytest.fixture(scope="session")
def database_url(postgres_container: PostgresContainer) -> str:
    """Get the database URL from the container."""
    # Get connection URL and convert to asyncpg format
    url: str = postgres_container.get_connection_url()
    # Replace psycopg2 with asyncpg driver
    return url.replace("postgresql+psycopg2://", "postgresql+asyncpg://")


@pytest_asyncio.fixture(scope="function")
async def async_engine(database_url: str) -> AsyncGenerator[AsyncEngine, None]:
    """Create an async engine for testing with proper isolation (function scope)."""
    engine = create_async_engine(
        database_url,
        poolclass=NullPool,  # Disable pooling for test isolation
        echo=False,
    )

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Drop tables after each test for isolation
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="module")
async def shared_async_engine(database_url: str) -> AsyncGenerator[AsyncEngine, None]:
    """Create an async engine for testing with module scope for performance."""
    engine = create_async_engine(
        database_url,
        poolclass=NullPool,  # Disable pooling for test isolation
        echo=False,
    )

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Drop tables after module
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db(async_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    """Function-scoped database session with complete isolation.

    Use this fixture when you need complete test isolation and don't mind
    the performance overhead of creating/dropping tables for each test.

    Example:
        async def test_user_creation(db):
            user = User(email="test@example.com")
            db.add(user)
            await db.commit()
            # Test is completely isolated
    """
    async_session_maker = async_sessionmaker(
        async_engine,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    async with async_session_maker() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture(scope="module")
async def shared_db(
    shared_async_engine: AsyncEngine,
) -> AsyncGenerator[AsyncSession, None]:
    """Module-scoped database session for performance-critical tests.

    Use this fixture when you need better performance and can handle
    some data persistence between tests in the same module. Tests should
    clean up their own data or use transactions that get rolled back.

    Example:
        async def test_bulk_operations(shared_db):
            # Faster for tests that create lots of data
            users = [User(email=f"user{i}@example.com") for i in range(100)]
            shared_db.add_all(users)
            await shared_db.commit()
    """
    async_session_maker = async_sessionmaker(
        shared_async_engine,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    async with async_session_maker() as session:
        yield session
        await session.rollback()


@pytest.fixture(scope="function")
def sync_engine(database_url: str) -> Generator[Any, None, None]:
    """Create a sync engine for testing non-async code."""
    # Convert async URL to sync format
    sync_url = database_url.replace("postgresql+asyncpg://", "postgresql://")

    engine = create_engine(
        sync_url,
        poolclass=NullPool,
        echo=False,
    )

    yield engine
    engine.dispose()


@pytest.fixture(scope="function")
def sync_session(
    async_engine: AsyncEngine, sync_engine: Any
) -> Generator[Session, None, None]:
    """Create a sync session for testing non-async code."""
    # Depend on async_engine to ensure tables are created
    session_local = sessionmaker(bind=sync_engine, expire_on_commit=False)

    session = session_local()
    yield session
    session.rollback()
    session.close()


@pytest.fixture(scope="function")
def app(db: AsyncSession) -> Generator[FastAPI, None, None]:
    """Create test app with database dependency override."""
    # Import here to avoid circular imports
    from pattern_stack.main import app as main_app

    test_app = main_app

    # Override the get_db dependency
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db

    test_app.dependency_overrides[get_db] = override_get_db

    yield test_app

    # Clear overrides
    test_app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def client(app: FastAPI) -> TestClient:
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def anyio_backend() -> str:
    """Configure anyio for pytest-asyncio."""
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_singletons() -> Generator[None, None, None]:
    """Reset any singleton instances between tests."""
    # Reset the database engine singleton if it exists
    from pattern_stack.atoms.data.database import _db_engine
    from pattern_stack.atoms.data.session import reset_session_managers

    # Clear the engine and session managers if they exist
    _db_engine.reset()
    reset_session_managers()

    yield

    # Cleanup after test - reset to None to avoid test pollution
    _db_engine.reset()
    reset_session_managers()


@pytest.fixture
def reset_event_store() -> Generator[None, None, None]:
    """Reset the event store singleton between tests.

    This fixture ensures clean state for event store tests by resetting
    the singleton instance before and after each test.

    Example:
        def test_event_store(reset_event_store):
            # Event store starts in clean state
            store = get_event_store()
            # Test is isolated from other tests
    """
    from pattern_stack.atoms.shared.events.factory import (
        reset_event_store as reset_store,
    )

    # Reset before test
    reset_store()

    yield

    # Reset after test
    reset_store()
