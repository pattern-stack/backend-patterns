"""Fixtures for storage integration tests."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.session import AsyncSessionManager, SessionConfig

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Generator

# Check if running against real MinIO
MINIO_URL = os.getenv("MINIO_URL", "http://localhost:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")

# PostgreSQL connection for integration tests
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://pattern_stack:password@localhost:5432/pattern_stack",
)


@pytest.fixture(scope="session")
def minio_url() -> str:
    """Get MinIO URL for testing."""
    return MINIO_URL


@pytest.fixture(scope="session")
def minio_credentials() -> dict[str, str]:
    """Get MinIO credentials."""
    return {
        "access_key": MINIO_ACCESS_KEY,
        "secret_key": MINIO_SECRET_KEY,
    }


@pytest.fixture(scope="function")
def configure_storage_for_minio(
    minio_url: str, minio_credentials: dict[str, str]
) -> Generator:
    """Configure storage to use MinIO for storage tests."""
    # Set environment variables (using new STORAGE_* settings)
    os.environ["STORAGE_BACKEND"] = "s3"
    os.environ["STORAGE_ENDPOINT"] = minio_url
    os.environ["STORAGE_ACCESS_KEY"] = minio_credentials["access_key"]
    os.environ["STORAGE_SECRET_KEY"] = minio_credentials["secret_key"]

    # Clear settings cache to pick up new env vars
    from pattern_stack.atoms.config.settings import get_settings

    get_settings.cache_clear()

    # Reset storage factory
    from pattern_stack.atoms.storage.factory import reset_storage

    reset_storage()

    yield

    # Cleanup environment variables
    os.environ.pop("STORAGE_BACKEND", None)
    os.environ.pop("STORAGE_ENDPOINT", None)
    os.environ.pop("STORAGE_ACCESS_KEY", None)
    os.environ.pop("STORAGE_SECRET_KEY", None)

    # Reset factories and caches
    reset_storage()
    get_settings.cache_clear()


@pytest.fixture
def small_text_file() -> bytes:
    """Generate small text file for testing."""
    return b"Hello from Pattern Stack storage tests!\n" * 10


@pytest.fixture
def medium_binary_file() -> bytes:
    """Generate medium binary file (~1MB)."""
    return os.urandom(1024 * 1024)


@pytest.fixture
def large_binary_file() -> bytes:
    """Generate large binary file (~10MB) for slow tests."""
    return os.urandom(10 * 1024 * 1024)


@pytest.fixture
def sample_metadata() -> dict[str, str]:
    """Generate sample metadata."""
    return {
        "content-type": "text/plain",
        "author": "test-suite",
        "tags": "test,integration",
    }


@pytest_asyncio.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session for integration testing.

    Uses the real PostgreSQL service running via docker-compose.
    Skips if PostgreSQL is not available (e.g., in CI without services).
    """
    import socket

    # Check if PostgreSQL is available
    def is_postgres_available() -> bool:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(("localhost", 5432))
            sock.close()
            return result == 0
        except Exception:
            return False

    if not is_postgres_available():
        pytest.skip(
            "PostgreSQL not available (integration test requires: make services-up)"
        )

    # Create async engine
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
    )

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
