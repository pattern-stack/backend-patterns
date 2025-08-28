"""Fixtures for pattern tests."""

from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.events import (
    EventStoreConfig,
    reset_event_store,
)

# Import database fixtures to make them available in this test module
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
    db,
    postgres_container,
)


@pytest.fixture
def async_session(db: AsyncSession) -> AsyncSession:  # noqa: F811
    """Alias db fixture as async_session for test compatibility."""
    return db


@pytest.fixture
async def mock_event_store():
    """Mock event store for isolated testing."""
    # Reset and configure for testing with memory backend
    reset_event_store()
    EventStoreConfig.configure_for_testing()

    # Now get the memory event store
    from pattern_stack.atoms.events import get_event_store

    store = get_event_store()

    # Mock the emit method to track calls
    original_emit = store.emit
    emitted_events = []

    async def track_emit(event_data):
        """Track emitted events and call original."""
        result = await original_emit(event_data)
        emitted_events.append(result)
        return result

    # Create an AsyncMock that delegates to our tracking function
    mock_emit = AsyncMock(side_effect=track_emit)
    store.emit = mock_emit
    store.emitted_events = emitted_events

    yield store

    # Cleanup
    reset_event_store()


@pytest.fixture
async def real_event_store():
    """Real event store for integration tests."""
    # Configure for testing with memory backend to avoid database dependency
    reset_event_store()
    EventStoreConfig.configure_for_testing()

    from pattern_stack.atoms.events import get_event_store

    store = get_event_store()

    yield store

    # Cleanup
    reset_event_store()
