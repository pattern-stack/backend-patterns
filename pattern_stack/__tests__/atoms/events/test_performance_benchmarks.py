"""Performance benchmarks for EventBus and MemoryEventStore.

Run with:
  make test-benchmark
"""

import asyncio
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

import pytest

from pattern_stack.atoms.events.backends.memory import MemoryEventStore
from pattern_stack.atoms.events.types import EventCategory, EventData
from pattern_stack.atoms.shared.events import (
    Event,
    EventBus,
    get_event_bus,
    set_event_bus,
)


# Simple event type for bus-only benchmarks
@dataclass(frozen=True)
class _BenchEvent(Event):
    _event_type: str = "bench.event"
    payload: dict[str, Any] = field(default_factory=dict)

    @property
    def event_type(self) -> str:
        return self._event_type


@pytest.fixture(autouse=True)
def reset_bus() -> None:
    """Reset global EventBus before each benchmark case to isolate handlers."""
    set_event_bus(EventBus())


def _make_event() -> EventData:
    return EventData(
        event_category=EventCategory.BUSINESS,
        event_type="user.updated",
        entity_type="User",
        entity_id=uuid4(),
        metadata={"bench": True},
    )


@pytest.mark.benchmark(group="eventbus_publish")
def test_eventbus_publish_no_handlers(benchmark: Any) -> None:
    bus = get_event_bus()
    evt = _BenchEvent(payload={"x": 1})

    def run() -> None:
        return asyncio.run(bus.publish(evt))

    benchmark(run)


@pytest.mark.benchmark(group="eventbus_publish")
def test_eventbus_publish_many_handlers(benchmark: Any) -> None:
    bus = get_event_bus()
    evt = _BenchEvent(payload={"x": 1})

    async def handler(_: Event) -> None:
        return None

    # Register 20 lightweight handlers
    for i in range(20):
        bus.subscribe("bench.event", handler, priority=i)

    def run() -> None:
        return asyncio.run(bus.publish(evt))

    benchmark(run)


@pytest.mark.benchmark(group="memory_store_emit")
def test_memory_store_emit_no_bus(benchmark: Any) -> None:
    store = MemoryEventStore(publish_to_bus=False)
    event = _make_event()

    def run() -> None:
        return asyncio.run(store.emit(event))

    benchmark(run)


@pytest.mark.benchmark(group="memory_store_emit")
def test_memory_store_emit_with_bus_no_handlers(benchmark: Any) -> None:
    store = MemoryEventStore(publish_to_bus=True)
    event = _make_event()

    async def run() -> None:
        await store.emit(event)
        # Let background publish complete
        await asyncio.sleep(0)

    benchmark(lambda: asyncio.run(run()))


@pytest.mark.benchmark(group="memory_store_batch")
def test_memory_store_emit_batch_with_bus(benchmark: Any) -> None:
    store = MemoryEventStore(publish_to_bus=True)
    events = [_make_event() for _ in range(100)]

    async def run() -> None:
        await store.emit_batch(events)
        await asyncio.sleep(0)

    benchmark(lambda: asyncio.run(run()))


@pytest.mark.benchmark(group="memory_store_concurrency")
def test_memory_store_backpressure_slow_handlers(benchmark: Any) -> None:
    store = MemoryEventStore(publish_to_bus=True, max_publish_concurrency=4)
    bus = get_event_bus()

    async def slow_handler(_: Event) -> None:
        await asyncio.sleep(0.002)

    bus.subscribe("business.user.updated", slow_handler)

    async def run() -> None:
        # Emit a burst; bounded concurrency should cap simultaneous handler runs
        tasks = [store.emit(_make_event()) for _ in range(50)]
        await asyncio.gather(*tasks)
        await store.shutdown()

    benchmark(lambda: asyncio.run(run()))
