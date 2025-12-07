"""Specific tests for MemoryBroadcastBackend behavior."""

from __future__ import annotations

from typing import Any

import pytest

from pattern_stack.atoms.broadcast.backends.memory import MemoryBroadcastBackend


@pytest.mark.asyncio
async def test_broadcast_delivers_to_subscriber() -> None:
    """Test that broadcast delivers events to subscribed handlers."""
    backend = MemoryBroadcastBackend()
    received: list[tuple[str, dict[str, Any]]] = []

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        received.append((event_type, payload))

    await backend.subscribe("orders", handler)
    await backend.broadcast("orders", "order.created", {"id": "123"})

    assert len(received) == 1
    assert received[0] == ("order.created", {"id": "123"})


@pytest.mark.asyncio
async def test_broadcast_to_multiple_subscribers() -> None:
    """Test that broadcast delivers to all subscribers."""
    backend = MemoryBroadcastBackend()
    received1: list[str] = []
    received2: list[str] = []

    async def handler1(event_type: str, payload: dict[str, Any]) -> None:
        received1.append(event_type)

    async def handler2(event_type: str, payload: dict[str, Any]) -> None:
        received2.append(event_type)

    await backend.subscribe("orders", handler1)
    await backend.subscribe("orders", handler2)
    await backend.broadcast("orders", "order.created", {})

    assert len(received1) == 1
    assert len(received2) == 1


@pytest.mark.asyncio
async def test_broadcast_to_wrong_channel_not_received() -> None:
    """Test that broadcasts to different channels are isolated."""
    backend = MemoryBroadcastBackend()
    received: list[str] = []

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        received.append(event_type)

    await backend.subscribe("orders", handler)
    await backend.broadcast("products", "product.created", {})  # Different channel

    assert len(received) == 0


@pytest.mark.asyncio
async def test_unsubscribe_stops_delivery() -> None:
    """Test that unsubscribe stops event delivery."""
    backend = MemoryBroadcastBackend()
    received: list[str] = []

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        received.append(event_type)

    await backend.subscribe("orders", handler)
    await backend.broadcast("orders", "order.created", {})
    assert len(received) == 1

    await backend.unsubscribe("orders")
    await backend.broadcast("orders", "order.updated", {})
    assert len(received) == 1  # No new events


@pytest.mark.asyncio
async def test_handler_error_does_not_stop_other_handlers() -> None:
    """Test that one handler error doesn't affect others."""
    backend = MemoryBroadcastBackend()
    received: list[str] = []

    async def failing_handler(event_type: str, payload: dict[str, Any]) -> None:
        raise ValueError("Handler error")

    async def working_handler(event_type: str, payload: dict[str, Any]) -> None:
        received.append(event_type)

    await backend.subscribe("orders", failing_handler)
    await backend.subscribe("orders", working_handler)

    # Should not raise, and working handler should still be called
    await backend.broadcast("orders", "order.created", {})
    assert len(received) == 1


@pytest.mark.asyncio
async def test_close_clears_subscriptions() -> None:
    """Test that close clears all subscriptions."""
    backend = MemoryBroadcastBackend()

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        pass

    await backend.subscribe("orders", handler)
    await backend.subscribe("products", handler)

    assert len(backend.get_all_channels()) == 2

    await backend.close()

    assert len(backend.get_all_channels()) == 0


@pytest.mark.asyncio
async def test_get_subscriber_count() -> None:
    """Test subscriber count tracking."""
    backend = MemoryBroadcastBackend()

    async def handler1(event_type: str, payload: dict[str, Any]) -> None:
        pass

    async def handler2(event_type: str, payload: dict[str, Any]) -> None:
        pass

    assert backend.get_subscriber_count("orders") == 0

    await backend.subscribe("orders", handler1)
    assert backend.get_subscriber_count("orders") == 1

    await backend.subscribe("orders", handler2)
    assert backend.get_subscriber_count("orders") == 2


@pytest.mark.asyncio
async def test_broadcast_with_no_subscribers() -> None:
    """Test that broadcast with no subscribers doesn't raise."""
    backend = MemoryBroadcastBackend()

    # Should not raise
    await backend.broadcast("nonexistent", "event.type", {"data": "value"})
