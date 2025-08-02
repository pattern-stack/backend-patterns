"""PostgreSQL-specific test fixtures using testcontainers.

This module provides PostgreSQL-specific testing utilities and fixtures
for Pattern Stack applications that require PostgreSQL features.
"""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from testcontainers.postgres import PostgresContainer

from pattern_stack.atoms.database import Base


@pytest.fixture(scope="session")
def postgres_container():
    """Create a PostgreSQL container for testing."""
    postgres = PostgresContainer("postgres:15-alpine")
    postgres.start()
    yield postgres
    postgres.stop()


@pytest_asyncio.fixture
async def postgres_engine(postgres_container):
    """Create an async engine for PostgreSQL testing."""
    # Get connection URL from container
    connection_url = postgres_container.get_connection_url()
    # Convert to async URL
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
async def postgres_session(postgres_engine):
    """Create a PostgreSQL session for testing."""
    async_session_maker = sessionmaker(
        postgres_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        yield session
        await session.rollback()
