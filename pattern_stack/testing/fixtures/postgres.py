"""PostgreSQL-specific test fixtures using testcontainers.

This module provides PostgreSQL-specific testing utilities and fixtures
for Pattern Stack applications that require PostgreSQL features.
"""

import os
from collections.abc import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool
from testcontainers.postgres import PostgresContainer

from pattern_stack.atoms.data.database import Base


class CIPostgresContainer:
    """Mock PostgreSQL container that uses CI-provided database."""

    def __init__(self, database_url: str):
        self._database_url = database_url

    def get_connection_url(self) -> str:
        """Return the CI-provided database URL."""
        return self._database_url

    def start(self) -> None:
        """No-op for CI environment."""

    def stop(self) -> None:
        """No-op for CI environment."""


@pytest.fixture(scope="session")
def postgres_container() -> Generator[
    PostgresContainer | CIPostgresContainer, None, None
]:
    """Create a PostgreSQL container for testing."""
    # Check if we're in CI with a provided database URL
    ci_database_url = os.getenv("DATABASE_URL") or os.getenv("TEST_DATABASE_URL")

    if ci_database_url and os.getenv("CI"):
        # Use CI-provided PostgreSQL database
        container = CIPostgresContainer(ci_database_url)
        container.start()
        yield container
        container.stop()
    else:
        # Use testcontainers for local development
        postgres = PostgresContainer("postgres:15-alpine")
        postgres.start()
        yield postgres
        postgres.stop()


@pytest_asyncio.fixture
async def postgres_engine(
    postgres_container: PostgresContainer | CIPostgresContainer,
) -> AsyncGenerator[AsyncEngine, None]:
    """Create an async engine for PostgreSQL testing."""
    # Get connection URL from container
    connection_url = postgres_container.get_connection_url()

    # Convert to async URL if needed
    if "postgresql+asyncpg://" in connection_url:
        async_url = connection_url
    elif "postgresql+psycopg2://" in connection_url:
        async_url = connection_url.replace(
            "postgresql+psycopg2://", "postgresql+asyncpg://"
        )
    else:
        async_url = connection_url.replace("postgresql://", "postgresql+asyncpg://")

    engine = create_async_engine(
        async_url,
        poolclass=NullPool,  # Disable pooling for tests
        echo=False,
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Clean up
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def postgres_session(
    postgres_engine: AsyncEngine,
) -> AsyncGenerator[AsyncSession, None]:
    """Create a PostgreSQL session for testing."""
    async_session_maker = async_sessionmaker(
        postgres_engine,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        yield session
        await session.rollback()
