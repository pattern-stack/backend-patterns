"""Fixtures for pattern tests."""

from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.shared.events import (
    EventStoreConfig,
    get_event_system,
    reset_event_store,
    reset_event_system,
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
def worker_id(request):
    """Get the xdist worker ID for parallel test execution.

    Returns 'master' when not running in parallel, or 'gw0', 'gw1', etc.
    when running with pytest-xdist.
    """
    return getattr(request.config, "workerinput", {}).get("workerid", "master")


@pytest.fixture
async def mock_event_store():
    """Mock event store for isolated testing."""
    # Reset and configure for testing with memory backend
    reset_event_store()
    EventStoreConfig.configure_for_testing()

    # Get both the event store and event system
    from pattern_stack.atoms.shared.events import get_event_store

    store = get_event_store()
    system = get_event_system()

    # Mock the emit method on the store to track calls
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

    # Also track emit_sync calls on the EventSystem (for synchronous state transitions)
    def track_emit_sync(event_data, **kwargs):
        """Track sync emitted events."""
        # Create the event and add to emitted_events
        from pattern_stack.atoms.shared.events.models import SystemEvent

        event = SystemEvent(**event_data.to_dict())
        emitted_events.append(event)
        # Also record the call for assertions
        mock_emit.call_args_list.append(((event_data,), {}))
        return event

    system.emit_sync = track_emit_sync

    yield store

    # Cleanup
    reset_event_store()
    reset_event_system()


@pytest.fixture
async def real_event_store():
    """Real event store for integration tests."""
    # Reset both systems for clean state
    reset_event_store()
    reset_event_system()

    # Configure for testing with memory backend
    EventStoreConfig.configure_for_testing()

    from pattern_stack.atoms.shared.events import get_event_store

    store = get_event_store()

    yield store

    # Cleanup
    reset_event_store()
    reset_event_system()
