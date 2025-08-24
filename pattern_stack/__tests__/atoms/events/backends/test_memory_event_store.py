"""Tests for MemoryEventStore integration with EventBus.

Covers publish disabling, error handling, batching, and task cleanup.
"""

import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from pattern_stack.atoms.events.backends.memory import MemoryEventStore
from pattern_stack.atoms.events.types import EventCategory, EventData


def _make_event() -> EventData:
    return EventData(
        event_category=EventCategory.BUSINESS,
        event_type="unit.tested",
        entity_type="Unit",
        entity_id=uuid4(),
        metadata={"k": "v"},
    )


@pytest.mark.asyncio
async def test_memory_store_publish_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    """When disabled, store should not touch the EventBus or create tasks."""
    # Force get_event_bus to raise if called (to verify it's not used)
    monkeypatch.setattr(
        "pattern_stack.atoms.shared.events.get_event_bus",
        lambda: None,
        raising=True,
    )

    store = MemoryEventStore(publish_to_bus=False)
    event = await store.emit(_make_event())

    assert event is not None
    assert len(store.events) == 1
    # No pending tasks should be created
    assert getattr(store, "_pending_tasks", set()) == set()
    assert store._event_bus is None


def test_memory_store_init_raises_without_eventbus(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If publish_to_bus=True but EventBus is unavailable, raise RuntimeError."""
    monkeypatch.setattr(
        "pattern_stack.atoms.shared.events.get_event_bus",
        lambda: None,
        raising=True,
    )
    with pytest.raises(RuntimeError):
        _ = MemoryEventStore(publish_to_bus=True)


@pytest.mark.asyncio
async def test_memory_store_handles_publish_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Publish failures should not prevent event storage and should be cleaned up."""
    store = MemoryEventStore(publish_to_bus=True)
    assert store._event_bus is not None

    # Make publish raise to simulate handler failure
    monkeypatch.setattr(
        store._event_bus, "publish", AsyncMock(side_effect=Exception("boom"))
    )

    event = await store.emit(_make_event())
    assert event is not None
    assert len(store.events) == 1

    # Let background task run and fail
    await asyncio.sleep(0.01)

    # Task should be removed from tracking even on failure
    assert getattr(store, "_pending_tasks", set()) == set()


@pytest.mark.asyncio
async def test_memory_store_emit_batch_publishes_all(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = MemoryEventStore(publish_to_bus=True)
    assert store._event_bus is not None

    publish_mock = AsyncMock()
    monkeypatch.setattr(store._event_bus, "publish", publish_mock)

    events = [_make_event() for _ in range(3)]
    stored = await store.emit_batch(events)
    assert len(stored) == 3
    assert len(store.events) == 3

    # Allow background tasks to execute
    await asyncio.sleep(0.01)

    assert publish_mock.await_count == 3
    assert getattr(store, "_pending_tasks", set()) == set()


@pytest.mark.asyncio
async def test_memory_store_shutdown_cancels_pending_tasks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = MemoryEventStore(publish_to_bus=True)
    assert store._event_bus is not None

    async def slow_publish(event):
        await asyncio.sleep(1.0)

    monkeypatch.setattr(store._event_bus, "publish", slow_publish)

    # Emit several events to create pending tasks
    for _ in range(5):
        await store.emit(_make_event())

    assert len(store._pending_tasks) == 5

    # Cancel pending tasks and ensure cleanup
    await store.shutdown()
    assert len(store._pending_tasks) == 0


@pytest.mark.asyncio
async def test_memory_store_limits_publish_concurrency(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify that publish concurrency is limited when configured."""
    store = MemoryEventStore(publish_to_bus=True, max_publish_concurrency=2)
    assert store._event_bus is not None

    current = 0
    peak = 0
    lock = asyncio.Lock()

    async def limited_publish(event):
        nonlocal current, peak
        async with lock:
            current += 1
            peak = max(peak, current)
        await asyncio.sleep(0.05)
        async with lock:
            current -= 1

    monkeypatch.setattr(store._event_bus, "publish", limited_publish)

    for _ in range(5):
        await store.emit(_make_event())

    # Allow time for tasks to run
    await asyncio.sleep(0.2)

    # Concurrency should not exceed 2
    assert peak <= 2
