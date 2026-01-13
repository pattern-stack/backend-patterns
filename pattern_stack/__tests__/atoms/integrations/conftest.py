"""Fixtures for integrations subsystem tests."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any, ClassVar
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.session import AsyncSessionManager, SessionConfig
from pattern_stack.atoms.integrations import IntegrationMixin, SyncRecord, SyncStatus
from pattern_stack.atoms.patterns import BasePattern, Field

# Use SQLite for fast testing (can use TEST_DB=postgresql for full integration)
USE_SQLITE = os.getenv("TEST_DB", "sqlite").lower() == "sqlite"

if not USE_SQLITE:
    from pattern_stack.testing.fixtures.postgres import postgres_container  # noqa: F401


@pytest.fixture
def database_url(request: pytest.FixtureRequest) -> str:
    """Provide a test database URL."""
    if USE_SQLITE:
        return "sqlite+aiosqlite:///:memory:"
    container = request.getfixturevalue("postgres_container")
    url: str = container.get_connection_url()
    if "postgresql+psycopg2://" in url:
        return url.replace("postgresql+psycopg2://", "postgresql+asyncpg://")
    return url.replace("postgresql://", "postgresql+asyncpg://")


@pytest_asyncio.fixture
async def db(database_url: str) -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session for testing."""
    engine = create_async_engine(database_url, echo=False, pool_pre_ping=True)

    if USE_SQLITE:

        @event.listens_for(engine.sync_engine, "connect")
        def set_sqlite_pragma(dbapi_connection: Any, connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_manager = AsyncSessionManager(engine, SessionConfig())

    async with session_manager.get_session() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


# Test model with IntegrationMixin
class TestContact(BasePattern, IntegrationMixin):
    """Test model for integration tests."""

    __tablename__ = "test_contacts_integration"
    __table_args__: ClassVar[dict] = {"extend_existing": True}

    name = Field(str, required=True, max_length=100)
    email = Field(str, max_length=255)


class TestDeal(BasePattern, IntegrationMixin):
    """Another test model to verify entity_type differentiation."""

    __tablename__ = "test_deals_integration"
    __table_args__: ClassVar[dict] = {"extend_existing": True}

    title = Field(str, required=True, max_length=200)
    value = Field(int, default=0)


@pytest.fixture
def test_contact_id() -> str:
    """Generate a unique ID for test contacts."""
    return str(uuid4())


@pytest.fixture
def test_contact(test_contact_id: str) -> TestContact:
    """Create a test contact instance."""
    contact = TestContact(name="John Doe", email="john@example.com")
    # Manually set ID for testing (normally set by DB)
    object.__setattr__(contact, "id", uuid4())
    return contact


@pytest.fixture
def test_deal() -> TestDeal:
    """Create a test deal instance."""
    deal = TestDeal(title="Big Deal", value=10000)
    object.__setattr__(deal, "id", uuid4())
    return deal


@pytest.fixture
async def sync_record_factory(db_session: AsyncSession):
    """Factory for creating SyncRecord instances."""

    async def _create(
        entity_type: str = "TestContact",
        entity_id: str | None = None,
        provider: str = "jira",
        external_id: str = "PROJ-123",
        status: str = SyncStatus.PENDING.value,
    ) -> SyncRecord:
        record = SyncRecord(
            entity_type=entity_type,
            entity_id=uuid4() if entity_id is None else entity_id,
            provider=provider,
            external_id=external_id,
            status=status,
        )
        db_session.add(record)
        await db_session.flush()
        return record

    return _create
