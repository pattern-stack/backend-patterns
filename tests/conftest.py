"""Pytest configuration with Testcontainers PostgreSQL support."""

import asyncio
import os
import sys
from collections.abc import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool
from testcontainers.postgres import PostgresContainer

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Set test environment before any app imports
os.environ["ENVIRONMENT"] = "testing"

from pattern_stack.atoms.data.session import get_db
from pattern_stack.atoms.database import Base
from tests.test_app import create_test_app


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def postgres_container():
    """Create a PostgreSQL container for the test session."""
    postgres = PostgresContainer(
        image="postgres:15-alpine",
        username="test_user",
        password="test_pass",
        dbname="test_db",
        driver="asyncpg",
    )
    postgres.start()

    # Wait for container to be ready
    import time
    time.sleep(2)

    yield postgres

    postgres.stop()


@pytest.fixture(scope="session")
def database_url(postgres_container) -> str:
    """Get the database URL from the container."""
    # Get connection URL and convert to asyncpg format
    url = postgres_container.get_connection_url()
    # Replace psycopg2 with asyncpg driver
    return url.replace("postgresql+psycopg2://", "postgresql+asyncpg://")


@pytest_asyncio.fixture(scope="function")
async def async_engine(database_url: str):
    """Create an async engine for testing with proper isolation."""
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


@pytest_asyncio.fixture(scope="function")
async def async_session(async_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create an async session for testing with automatic cleanup."""
    async_session_maker = sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    async with async_session_maker() as session:
        yield session
        await session.rollback()


@pytest.fixture(scope="function")
def sync_engine(database_url: str):
    """Create a sync engine for testing non-async code."""
    # Convert async URL to sync format
    sync_url = database_url.replace("postgresql+asyncpg://", "postgresql://")

    engine = create_engine(
        sync_url,
        poolclass=NullPool,
        echo=False,
    )

    # Don't create tables here - let async_engine handle it
    # Base.metadata.create_all(bind=engine)

    yield engine

    # Don't drop tables here - let async_engine handle it
    # Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def sync_session(async_engine, sync_engine) -> Generator[Session, None, None]:
    """Create a sync session for testing non-async code."""
    # Depend on async_engine to ensure tables are created
    session_local = sessionmaker(bind=sync_engine, expire_on_commit=False)

    session = session_local()
    yield session
    session.rollback()
    session.close()


@pytest.fixture(scope="function")
def app(async_session: AsyncSession) -> FastAPI:
    """Create test app with database dependency override."""
    test_app = create_test_app()

    # Override the get_db dependency
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield async_session

    test_app.dependency_overrides[get_db] = override_get_db

    yield test_app

    # Clear overrides
    test_app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def client(app: FastAPI) -> TestClient:
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def anyio_backend():
    """Configure anyio for pytest-asyncio."""
    return "asyncio"


@pytest.fixture
def mock_nba_api(mocker):
    """Mock external NBA API calls."""
    return mocker.patch("pattern_stack.atoms.external.nba_api.NBAAPIClient")


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset any singleton instances between tests."""
    # Reset the database engine singleton if it exists
    from pattern_stack.atoms.data.database import _db_engine
    if hasattr(_db_engine, "_engine"):
        _db_engine._engine = None

    yield

    # Cleanup after test
    if hasattr(_db_engine, "_engine"):
        _db_engine._engine = None

