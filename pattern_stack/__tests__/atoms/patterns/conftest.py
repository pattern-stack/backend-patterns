"""Fixtures for pattern testing."""

import threading
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

# Import database fixtures for integration tests
from pattern_stack.__tests__.atoms.data.conftest import *  # noqa: F403
from pattern_stack.atoms.events import EventCategory, EventStore, SystemEvent


@pytest.fixture
async def mock_event_store(monkeypatch):
    """Mock event store for isolated testing."""
    store = Mock(spec=EventStore)

    # Track emitted events (thread-safe like real store)
    emitted_events: list[SystemEvent] = []
    lock = threading.Lock()

    async def mock_emit(event_data):
        """Track emitted events and return a mock SystemEvent."""
        # Create a SystemEvent from the EventData
        event = SystemEvent(
            id=uuid4(),
            event_category=event_data.event_category
            if isinstance(event_data.event_category, EventCategory)
            else EventCategory(event_data.event_category),
            event_type=event_data.event_type,
            entity_type=event_data.entity_type,
            entity_id=event_data.entity_id,
            field_name=getattr(event_data, "field_name", None),
            old_value=getattr(event_data, "old_value", None),
            new_value=getattr(event_data, "new_value", None),
            state_from=getattr(event_data, "state_from", None),
            state_to=getattr(event_data, "state_to", None),
            metadata=getattr(event_data, "metadata", None) or {},
            user_id=getattr(event_data, "user_id", None),
            timestamp=getattr(event_data, "timestamp", None),
            expires_at=getattr(event_data, "expires_at", None),
        )
        with lock:
            emitted_events.append(event)
        return event

    async def mock_query(filters):
        """Return filtered events from tracked events."""
        results = []
        for event in emitted_events:
            # Apply basic filters
            if filters.entity_id and event.entity_id != filters.entity_id:
                continue
            if filters.event_category:
                cat_value = (
                    filters.event_category.value
                    if hasattr(filters.event_category, "value")
                    else filters.event_category
                )
                if event.event_category != cat_value:
                    continue
            if filters.event_type and event.event_type != filters.event_type:
                continue
            if filters.event_types and event.event_type not in filters.event_types:
                continue
            results.append(event)

        # Sort results properly like the real MemoryEventStore
        if filters.order_by == "timestamp":
            results.sort(key=lambda e: e.timestamp, reverse=filters.order_desc)
        elif filters.order_by == "event_type":
            results.sort(key=lambda e: e.event_type, reverse=filters.order_desc)
        elif filters.order_by == "entity_type":
            results.sort(key=lambda e: e.entity_type, reverse=filters.order_desc)

        # Apply pagination
        start = filters.offset
        end = start + filters.limit
        return results[start:end]

    store.emit = AsyncMock(side_effect=mock_emit)
    store.query = AsyncMock(side_effect=mock_query)
    store._events = emitted_events  # For direct access in tests

    # Patch the factory to return our mock
    monkeypatch.setattr(
        "pattern_stack.atoms.events.factory.get_event_store", lambda: store
    )

    # Also patch where it's imported in the event pattern module
    monkeypatch.setattr(
        "pattern_stack.atoms.patterns.event.get_event_store", lambda: store
    )

    # Also patch where it's imported in the base pattern module
    monkeypatch.setattr(
        "pattern_stack.atoms.patterns.base.get_event_store", lambda: store
    )

    # Also patch where it's imported in the catalog pattern module
    monkeypatch.setattr(
        "pattern_stack.atoms.events.service.get_event_store", lambda: store
    )

    # Also need to reset the cached event store and service
    monkeypatch.setattr("pattern_stack.atoms.events.factory._event_store", None)
    monkeypatch.setattr("pattern_stack.atoms.events.service._event_service", None)

    yield store


@pytest.fixture
async def real_event_store():
    """Real event store for integration tests."""
    from pattern_stack.atoms.events.factory import EventStoreConfig

    # Configure for testing with memory backend to avoid database dependency
    EventStoreConfig.configure_for_testing()

    from pattern_stack.atoms.events.factory import get_event_store

    return get_event_store()


@pytest.fixture
async def event_bus():
    """Event bus for integration tests."""
    from pattern_stack.atoms.shared.events import EventBus

    return EventBus()
