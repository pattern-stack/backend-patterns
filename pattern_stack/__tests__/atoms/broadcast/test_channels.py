"""Tests for Channel abstraction and channel factory."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from pattern_stack.atoms.broadcast import (
    Channel,
    InvalidChannelNameError,
    channel,
    reset_broadcast,
)
from pattern_stack.atoms.broadcast.backends.memory import MemoryBroadcastBackend


@pytest.mark.unit
def test_channel_creation() -> None:
    """Test basic channel creation works."""
    ch = channel("agent")
    assert isinstance(ch, Channel)
    assert ch.name == "agent"


@pytest.mark.unit
def test_channel_equality() -> None:
    """Test that channels with same name are equal."""
    ch1 = channel("agent")
    ch2 = channel("agent")
    assert ch1 == ch2
    assert hash(ch1) == hash(ch2)  # Frozen dataclasses are hashable


@pytest.mark.unit
def test_channel_inequality() -> None:
    """Test that channels with different names are not equal."""
    ch1 = channel("agent")
    ch2 = channel("trading")
    assert ch1 != ch2


@pytest.mark.unit
@pytest.mark.parametrize(
    "name",
    [
        "agent",
        "trading",
        "system",
        "AgentEvents",
        "agent_events",
        "agent-events",
        "agent.events",
        "agent_events_123",
        "a",  # Single letter is valid
        "A1B2C3",
    ],
)
def test_channel_name_validation_valid(name: str) -> None:
    """Test that valid channel names pass validation."""
    ch = channel(name)
    assert ch.name == name


@pytest.mark.unit
@pytest.mark.parametrize(
    "name",
    [
        "agent:events",  # Colon reserved
        "agent events",  # Space
        "agent/events",  # Slash
        "agent@events",  # At sign
        "123agent",  # Starts with number
        "_agent",  # Starts with underscore
        "-agent",  # Starts with hyphen
        ".agent",  # Starts with dot
        "",  # Empty
        "agent$",  # Dollar sign
        "agent#events",  # Hash
    ],
)
def test_channel_name_validation_invalid(name: str) -> None:
    """Test that invalid channel names raise InvalidChannelNameError."""
    with pytest.raises(InvalidChannelNameError) as exc_info:
        channel(name)
    assert "Invalid channel name" in str(exc_info.value)
    assert name in str(exc_info.value)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_channel_publish() -> None:
    """Test that publishing calls backend.broadcast with correct args."""
    # Create a mock backend
    mock_backend = AsyncMock()

    with patch(
        "pattern_stack.atoms.broadcast.get_broadcast",
        return_value=mock_backend,
    ):
        ch = channel("agent")
        await ch.publish("conversation.completed", {"conversation_id": "conv_123"})

        # Verify backend.broadcast was called with correct arguments
        mock_backend.broadcast.assert_called_once_with(
            "agent",
            "conversation.completed",
            {"conversation_id": "conv_123"},
        )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_channel_subscribe() -> None:
    """Test that subscribing calls backend.subscribe with correct args."""
    # Create a mock backend
    mock_backend = AsyncMock()

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        pass

    with patch(
        "pattern_stack.atoms.broadcast.get_broadcast",
        return_value=mock_backend,
    ):
        ch = channel("agent")
        await ch.subscribe(handler)

        # Verify backend.subscribe was called with correct arguments
        mock_backend.subscribe.assert_called_once_with("agent", handler)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_channel_isolation() -> None:
    """Test that events on one channel don't leak to another (integration test)."""
    # Use real memory backend for integration test
    backend = MemoryBroadcastBackend()
    reset_broadcast()  # Clear any existing backend

    with patch(
        "pattern_stack.atoms.broadcast.factory._broadcast_instance",
        backend,
    ):
        # Create two channels
        agent_channel = channel("agent")
        trading_channel = channel("trading")

        # Track events received
        agent_events: list[tuple[str, dict[str, Any]]] = []
        trading_events: list[tuple[str, dict[str, Any]]] = []

        async def agent_handler(event_type: str, payload: dict[str, Any]) -> None:
            agent_events.append((event_type, payload))

        async def trading_handler(event_type: str, payload: dict[str, Any]) -> None:
            trading_events.append((event_type, payload))

        # Subscribe to channels
        await agent_channel.subscribe(agent_handler)
        await trading_channel.subscribe(trading_handler)

        # Publish to agent channel
        await agent_channel.publish("conversation.completed", {"id": "conv_123"})

        # Publish to trading channel
        await trading_channel.publish("trade.executed", {"id": "trade_456"})

        # Verify isolation - each channel only received its own events
        assert len(agent_events) == 1
        assert agent_events[0] == ("conversation.completed", {"id": "conv_123"})

        assert len(trading_events) == 1
        assert trading_events[0] == ("trade.executed", {"id": "trade_456"})


@pytest.mark.integration
@pytest.mark.asyncio
async def test_channel_multiple_subscribers() -> None:
    """Test that multiple subscribers on same channel all receive events."""
    backend = MemoryBroadcastBackend()
    reset_broadcast()

    with patch(
        "pattern_stack.atoms.broadcast.factory._broadcast_instance",
        backend,
    ):
        ch = channel("agent")

        # Track events for multiple subscribers
        subscriber1_events: list[str] = []
        subscriber2_events: list[str] = []

        async def handler1(event_type: str, payload: dict[str, Any]) -> None:
            subscriber1_events.append(event_type)

        async def handler2(event_type: str, payload: dict[str, Any]) -> None:
            subscriber2_events.append(event_type)

        # Subscribe multiple handlers
        await ch.subscribe(handler1)
        await ch.subscribe(handler2)

        # Publish event
        await ch.publish("test.event", {"data": "value"})

        # Both subscribers should receive the event
        assert subscriber1_events == ["test.event"]
        assert subscriber2_events == ["test.event"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_channel_event_type_filtering() -> None:
    """Test that handlers can filter by event type within a channel."""
    backend = MemoryBroadcastBackend()
    reset_broadcast()

    with patch(
        "pattern_stack.atoms.broadcast.factory._broadcast_instance",
        backend,
    ):
        ch = channel("agent")

        # Track specific event types
        completed_events: list[dict[str, Any]] = []
        started_events: list[dict[str, Any]] = []

        async def handler(event_type: str, payload: dict[str, Any]) -> None:
            if event_type == "conversation.completed":
                completed_events.append(payload)
            elif event_type == "conversation.started":
                started_events.append(payload)

        await ch.subscribe(handler)

        # Publish different event types
        await ch.publish("conversation.started", {"id": "conv_1"})
        await ch.publish("conversation.completed", {"id": "conv_2"})
        await ch.publish("conversation.started", {"id": "conv_3"})

        # Verify filtering worked
        assert len(started_events) == 2
        assert started_events[0]["id"] == "conv_1"
        assert started_events[1]["id"] == "conv_3"

        assert len(completed_events) == 1
        assert completed_events[0]["id"] == "conv_2"


@pytest.mark.unit
def test_channel_frozen() -> None:
    """Test that Channel is frozen and immutable."""
    ch = channel("agent")

    # Should not be able to modify the name
    with pytest.raises(AttributeError):
        ch.name = "modified"  # type: ignore[misc]


@pytest.mark.unit
def test_invalid_channel_name_error_is_value_error() -> None:
    """Test that InvalidChannelNameError is a ValueError subclass."""
    assert issubclass(InvalidChannelNameError, ValueError)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_channel_with_real_backend_publish_subscribe_flow() -> None:
    """Test complete publish/subscribe flow with real backend."""
    backend = MemoryBroadcastBackend()
    reset_broadcast()

    with patch(
        "pattern_stack.atoms.broadcast.factory._broadcast_instance",
        backend,
    ):
        # Create channel
        ch = channel("orders")

        # Track received events
        received_events: list[tuple[str, dict[str, Any]]] = []

        async def order_handler(event_type: str, payload: dict[str, Any]) -> None:
            received_events.append((event_type, payload))

        # Subscribe
        await ch.subscribe(order_handler)

        # Publish multiple events
        await ch.publish("order.created", {"order_id": "123", "total": 100.0})
        await ch.publish("order.updated", {"order_id": "123", "status": "paid"})
        await ch.publish("order.shipped", {"order_id": "123", "tracking": "ABC123"})

        # Verify all events received
        assert len(received_events) == 3
        assert received_events[0][0] == "order.created"
        assert received_events[1][0] == "order.updated"
        assert received_events[2][0] == "order.shipped"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_channel_with_injected_backend() -> None:
    """Test that channels work with injected backend (no global dependency)."""
    # Create isolated backend
    test_backend = MemoryBroadcastBackend()

    # Create channel with injected backend - no patching needed!
    ch = channel("test", backend=test_backend)

    # Track received events
    received_events: list[tuple[str, dict[str, Any]]] = []

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        received_events.append((event_type, payload))

    # Subscribe and publish
    await ch.subscribe(handler)
    await ch.publish("test.event", {"value": 42})

    # Verify
    assert len(received_events) == 1
    assert received_events[0] == ("test.event", {"value": 42})


@pytest.mark.unit
@pytest.mark.asyncio
async def test_channel_injected_backend_isolation() -> None:
    """Test that injected backends are truly isolated from each other."""
    # Create two separate backends
    backend1 = MemoryBroadcastBackend()
    backend2 = MemoryBroadcastBackend()

    # Create channels with different backends
    ch1 = channel("events", backend=backend1)
    ch2 = channel("events", backend=backend2)  # Same name, different backend

    # Track events for each
    events1: list[str] = []
    events2: list[str] = []

    async def handler1(event_type: str, payload: dict[str, Any]) -> None:
        events1.append(event_type)

    async def handler2(event_type: str, payload: dict[str, Any]) -> None:
        events2.append(event_type)

    await ch1.subscribe(handler1)
    await ch2.subscribe(handler2)

    # Publish to ch1 only
    await ch1.publish("event.a", {})

    # Publish to ch2 only
    await ch2.publish("event.b", {})

    # Verify isolation
    assert events1 == ["event.a"]
    assert events2 == ["event.b"]


@pytest.mark.unit
def test_channel_equality_ignores_backend() -> None:
    """Test that channel equality is based on name only, not backend."""
    backend1 = MemoryBroadcastBackend()
    backend2 = MemoryBroadcastBackend()

    ch1 = channel("agent", backend=backend1)
    ch2 = channel("agent", backend=backend2)
    ch3 = channel("agent")  # No backend

    # All should be equal (compare=False on _backend field)
    assert ch1 == ch2
    assert ch2 == ch3
    assert ch1 == ch3


@pytest.mark.integration
@pytest.mark.asyncio
async def test_channel_broadcast_config_integration() -> None:
    """Integration test: Channel + BroadcastConfig working together.

    Demonstrates the intended usage pattern where:
    - BroadcastConfig provides metadata about what events a pattern emits
    - Channel handles the actual routing
    - Service layer ties them together
    """
    from pattern_stack.atoms.patterns.broadcast import BroadcastConfig

    # Simulate a Pattern's BroadcastConfig
    config = BroadcastConfig(
        channel="orders",
        events=["created", "completed", "cancelled"],
        enabled=True,
    )

    # Create isolated backend for testing
    test_backend = MemoryBroadcastBackend()

    # Service layer uses config to determine channel
    ch = channel(config.get_channel_name("Order"), backend=test_backend)

    # Track received events
    received: list[tuple[str, dict[str, Any]]] = []

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        received.append((event_type, payload))

    await ch.subscribe(handler)

    # Service layer publishes events (checking config first)
    if config.enabled and config.has_event("created"):
        await ch.publish("created", {"order_id": "123"})

    if config.enabled and config.has_event("completed"):
        await ch.publish("completed", {"order_id": "123"})

    # Try to publish an undeclared event (service layer would normally skip)
    if config.enabled and config.has_event("archived"):
        await ch.publish("archived", {"order_id": "123"})  # Won't run

    # Verify only declared events were published
    assert len(received) == 2
    assert received[0] == ("created", {"order_id": "123"})
    assert received[1] == ("completed", {"order_id": "123"})
