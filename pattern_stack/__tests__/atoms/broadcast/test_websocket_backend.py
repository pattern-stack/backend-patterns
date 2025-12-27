"""Tests for the WebSocket broadcast backend.

These tests cover:
1. Basic initialization and properties
2. WebSocket connection management
3. Subscription/unsubscription tracking
4. Broadcasting to subscribed clients
5. Dead connection cleanup
6. FastAPI router creation
7. Contract compliance
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from pattern_stack.atoms.broadcast.backends.websocket import WebSocketBroadcastBackend


class TestWebSocketBroadcastBackendInit:
    """Tests for initialization and basic properties."""

    def test_initialization(self) -> None:
        """Test backend initializes with correct default state."""
        backend = WebSocketBroadcastBackend()

        assert backend._connections == {}
        assert backend._all_connections == set()
        assert backend._router is None

    def test_supports_push(self) -> None:
        """Test that WebSocket backend reports push support."""
        backend = WebSocketBroadcastBackend()

        assert backend.supports_push is True

    @pytest.mark.asyncio
    async def test_health_check(self) -> None:
        """Test health check always returns True."""
        backend = WebSocketBroadcastBackend()

        assert await backend.health_check() is True


class TestWebSocketRouter:
    """Tests for FastAPI router creation."""

    def test_get_router_creates_router(self) -> None:
        """Test that get_router creates a FastAPI router."""
        backend = WebSocketBroadcastBackend()

        router = backend.get_router()

        assert router is not None
        assert router.prefix == "/ws"
        assert "broadcast" in router.tags

    def test_get_router_returns_same_instance(self) -> None:
        """Test that get_router returns the same router on subsequent calls."""
        backend = WebSocketBroadcastBackend()

        router1 = backend.get_router()
        router2 = backend.get_router()

        assert router1 is router2

    def test_router_has_websocket_route(self) -> None:
        """Test that router has a WebSocket endpoint."""
        backend = WebSocketBroadcastBackend()

        router = backend.get_router()

        # Check that there's a /ws/broadcast route (prefix + path)
        route_paths = [getattr(route, "path", None) for route in router.routes]
        assert "/ws/broadcast" in route_paths


class TestSubscriptionManagement:
    """Tests for subscription tracking."""

    @pytest.mark.asyncio
    async def test_add_subscription_tracks_channel(self) -> None:
        """Test that adding a subscription updates channel tracking."""
        backend = WebSocketBroadcastBackend()
        mock_ws = MagicMock()
        subscribed_channels: set[str] = set()

        await backend._add_subscription(mock_ws, "orders", subscribed_channels)

        assert "orders" in subscribed_channels
        assert backend.get_subscriber_count("orders") == 1

    @pytest.mark.asyncio
    async def test_add_multiple_subscriptions(self) -> None:
        """Test adding multiple subscriptions from the same connection."""
        backend = WebSocketBroadcastBackend()
        mock_ws = MagicMock()
        subscribed_channels: set[str] = set()

        await backend._add_subscription(mock_ws, "orders", subscribed_channels)
        await backend._add_subscription(mock_ws, "products", subscribed_channels)

        assert subscribed_channels == {"orders", "products"}
        assert backend.get_subscriber_count("orders") == 1
        assert backend.get_subscriber_count("products") == 1

    @pytest.mark.asyncio
    async def test_multiple_connections_same_channel(self) -> None:
        """Test multiple connections subscribing to the same channel."""
        backend = WebSocketBroadcastBackend()
        mock_ws1 = MagicMock()
        mock_ws2 = MagicMock()
        channels1: set[str] = set()
        channels2: set[str] = set()

        await backend._add_subscription(mock_ws1, "orders", channels1)
        await backend._add_subscription(mock_ws2, "orders", channels2)

        assert backend.get_subscriber_count("orders") == 2

    @pytest.mark.asyncio
    async def test_remove_subscription(self) -> None:
        """Test removing a subscription."""
        backend = WebSocketBroadcastBackend()
        mock_ws = MagicMock()
        subscribed_channels: set[str] = set()

        await backend._add_subscription(mock_ws, "orders", subscribed_channels)
        await backend._remove_subscription(mock_ws, "orders", subscribed_channels)

        assert "orders" not in subscribed_channels
        assert backend.get_subscriber_count("orders") == 0

    @pytest.mark.asyncio
    async def test_remove_subscription_cleans_up_empty_channel(self) -> None:
        """Test that empty channels are removed from tracking."""
        backend = WebSocketBroadcastBackend()
        mock_ws = MagicMock()
        subscribed_channels: set[str] = set()

        await backend._add_subscription(mock_ws, "orders", subscribed_channels)
        assert "orders" in backend._connections

        await backend._remove_subscription(mock_ws, "orders", subscribed_channels)
        assert "orders" not in backend._connections


class TestBroadcasting:
    """Tests for broadcast functionality."""

    @pytest.mark.asyncio
    async def test_broadcast_sends_to_subscribed_clients(self) -> None:
        """Test that broadcast sends messages to subscribed WebSocket clients."""
        backend = WebSocketBroadcastBackend()
        mock_ws = AsyncMock()
        subscribed_channels: set[str] = set()

        await backend._add_subscription(mock_ws, "orders", subscribed_channels)
        await backend.broadcast("orders", "order.created", {"id": "123"})

        mock_ws.send_json.assert_called_once_with(
            {
                "channel": "orders",
                "event": "order.created",
                "payload": {"id": "123"},
            }
        )

    @pytest.mark.asyncio
    async def test_broadcast_to_multiple_subscribers(self) -> None:
        """Test broadcasting to multiple subscribers."""
        backend = WebSocketBroadcastBackend()
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        channels1: set[str] = set()
        channels2: set[str] = set()

        await backend._add_subscription(mock_ws1, "orders", channels1)
        await backend._add_subscription(mock_ws2, "orders", channels2)
        await backend.broadcast("orders", "order.created", {"id": "123"})

        expected_message = {
            "channel": "orders",
            "event": "order.created",
            "payload": {"id": "123"},
        }
        mock_ws1.send_json.assert_called_once_with(expected_message)
        mock_ws2.send_json.assert_called_once_with(expected_message)

    @pytest.mark.asyncio
    async def test_broadcast_to_unsubscribed_channel(self) -> None:
        """Test that broadcast to channel with no subscribers doesn't raise."""
        backend = WebSocketBroadcastBackend()

        # Should not raise
        await backend.broadcast("nonexistent", "event.type", {"data": "value"})

    @pytest.mark.asyncio
    async def test_broadcast_only_to_correct_channel(self) -> None:
        """Test that broadcast only sends to the correct channel."""
        backend = WebSocketBroadcastBackend()
        mock_ws_orders = AsyncMock()
        mock_ws_products = AsyncMock()
        channels_orders: set[str] = set()
        channels_products: set[str] = set()

        await backend._add_subscription(mock_ws_orders, "orders", channels_orders)
        await backend._add_subscription(mock_ws_products, "products", channels_products)
        await backend.broadcast("orders", "order.created", {"id": "123"})

        mock_ws_orders.send_json.assert_called_once()
        mock_ws_products.send_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_broadcast_removes_dead_connections(self) -> None:
        """Test that broadcast cleans up dead connections."""
        backend = WebSocketBroadcastBackend()
        mock_ws_alive = AsyncMock()
        mock_ws_dead = AsyncMock()
        mock_ws_dead.send_json.side_effect = Exception("Connection closed")

        channels_alive: set[str] = set()
        channels_dead: set[str] = set()

        # Manually add to _all_connections to simulate real connection
        async with backend._lock:
            backend._all_connections.add(mock_ws_alive)
            backend._all_connections.add(mock_ws_dead)

        await backend._add_subscription(mock_ws_alive, "orders", channels_alive)
        await backend._add_subscription(mock_ws_dead, "orders", channels_dead)

        # Should still complete without raising
        await backend.broadcast("orders", "order.created", {"id": "123"})

        # Dead connection should be removed from channel
        assert backend.get_subscriber_count("orders") == 1
        # Dead connection should be removed from all_connections
        assert mock_ws_dead not in backend._all_connections


class TestConnectionCleanup:
    """Tests for connection cleanup."""

    @pytest.mark.asyncio
    async def test_cleanup_connection_removes_from_all_channels(self) -> None:
        """Test that cleanup removes connection from all subscribed channels."""
        backend = WebSocketBroadcastBackend()
        mock_ws = MagicMock()
        subscribed_channels: set[str] = set()

        # Simulate connection being tracked
        async with backend._lock:
            backend._all_connections.add(mock_ws)

        await backend._add_subscription(mock_ws, "orders", subscribed_channels)
        await backend._add_subscription(mock_ws, "products", subscribed_channels)

        await backend._cleanup_connection(mock_ws, subscribed_channels)

        assert mock_ws not in backend._all_connections
        assert backend.get_subscriber_count("orders") == 0
        assert backend.get_subscriber_count("products") == 0

    @pytest.mark.asyncio
    async def test_close_clears_all_connections(self) -> None:
        """Test that close clears all connections and subscriptions."""
        backend = WebSocketBroadcastBackend()
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        channels1: set[str] = set()
        channels2: set[str] = set()

        # Simulate connections being tracked
        async with backend._lock:
            backend._all_connections.add(mock_ws1)
            backend._all_connections.add(mock_ws2)

        await backend._add_subscription(mock_ws1, "orders", channels1)
        await backend._add_subscription(mock_ws2, "products", channels2)

        await backend.close()

        assert len(backend._all_connections) == 0
        assert len(backend._connections) == 0
        mock_ws1.close.assert_called_once()
        mock_ws2.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_close_handles_close_errors(self) -> None:
        """Test that close handles errors when closing connections."""
        backend = WebSocketBroadcastBackend()
        mock_ws = AsyncMock()
        mock_ws.close.side_effect = Exception("Close error")

        async with backend._lock:
            backend._all_connections.add(mock_ws)

        # Should not raise
        await backend.close()

        assert len(backend._all_connections) == 0


class TestSubscribeUnsubscribeMethods:
    """Tests for the subscribe/unsubscribe interface methods."""

    @pytest.mark.asyncio
    async def test_subscribe_is_noop(self) -> None:
        """Test that subscribe method is a no-op for WebSocket backend."""
        backend = WebSocketBroadcastBackend()

        async def handler(event_type: str, payload: dict[str, Any]) -> None:
            pass

        # Should not raise and should not change state
        await backend.subscribe("orders", handler)

        # No subscriptions should be added (WebSocket clients subscribe via messages)
        assert backend.get_subscriber_count("orders") == 0

    @pytest.mark.asyncio
    async def test_unsubscribe_is_noop(self) -> None:
        """Test that unsubscribe method is a no-op for WebSocket backend."""
        backend = WebSocketBroadcastBackend()

        # Should not raise
        await backend.unsubscribe("orders")


class TestTestingHelpers:
    """Tests for testing helper methods."""

    @pytest.mark.asyncio
    async def test_get_subscriber_count(self) -> None:
        """Test subscriber count tracking."""
        backend = WebSocketBroadcastBackend()
        mock_ws1 = MagicMock()
        mock_ws2 = MagicMock()
        channels1: set[str] = set()
        channels2: set[str] = set()

        assert backend.get_subscriber_count("orders") == 0

        await backend._add_subscription(mock_ws1, "orders", channels1)
        assert backend.get_subscriber_count("orders") == 1

        await backend._add_subscription(mock_ws2, "orders", channels2)
        assert backend.get_subscriber_count("orders") == 2

    @pytest.mark.asyncio
    async def test_get_all_channels(self) -> None:
        """Test getting all channels with subscribers."""
        backend = WebSocketBroadcastBackend()
        mock_ws = MagicMock()
        channels: set[str] = set()

        assert backend.get_all_channels() == []

        await backend._add_subscription(mock_ws, "orders", channels)
        await backend._add_subscription(mock_ws, "products", channels)

        all_channels = backend.get_all_channels()
        assert set(all_channels) == {"orders", "products"}

    @pytest.mark.asyncio
    async def test_get_total_connections(self) -> None:
        """Test total connection count tracking."""
        backend = WebSocketBroadcastBackend()
        mock_ws1 = MagicMock()
        mock_ws2 = MagicMock()

        assert backend.get_total_connections() == 0

        async with backend._lock:
            backend._all_connections.add(mock_ws1)
        assert backend.get_total_connections() == 1

        async with backend._lock:
            backend._all_connections.add(mock_ws2)
        assert backend.get_total_connections() == 2


class TestContextManager:
    """Tests for async context manager protocol."""

    @pytest.mark.asyncio
    async def test_context_manager_protocol(self) -> None:
        """Test that backend supports async context manager protocol."""
        async with WebSocketBroadcastBackend() as backend:
            assert isinstance(backend, WebSocketBroadcastBackend)
            await backend.broadcast("test", "test.event", {})

        # After exit, connections should be cleared
        assert backend.get_total_connections() == 0


class TestWebSocketBackendContract:
    """Tests for BroadcastBackend contract compliance."""

    @pytest.mark.asyncio
    async def test_implements_broadcast(self) -> None:
        """Test that WebSocket backend has broadcast method."""
        backend = WebSocketBroadcastBackend()

        # Should not raise
        await backend.broadcast("test", "test.event", {"key": "value"})

    @pytest.mark.asyncio
    async def test_implements_subscribe(self) -> None:
        """Test that WebSocket backend has subscribe method."""
        backend = WebSocketBroadcastBackend()

        async def handler(event_type: str, payload: dict[str, Any]) -> None:
            pass

        # Should not raise (even though it's a no-op)
        await backend.subscribe("test", handler)

    @pytest.mark.asyncio
    async def test_implements_unsubscribe(self) -> None:
        """Test that WebSocket backend has unsubscribe method."""
        backend = WebSocketBroadcastBackend()

        # Should not raise
        await backend.unsubscribe("test")

    @pytest.mark.asyncio
    async def test_implements_health_check(self) -> None:
        """Test that WebSocket backend has health_check method."""
        backend = WebSocketBroadcastBackend()

        assert await backend.health_check() is True

    @pytest.mark.asyncio
    async def test_implements_close(self) -> None:
        """Test that WebSocket backend has close method."""
        backend = WebSocketBroadcastBackend()

        await backend.close()  # Should not raise

    def test_implements_supports_push(self) -> None:
        """Test that WebSocket backend has supports_push property."""
        backend = WebSocketBroadcastBackend()

        assert backend.supports_push is True
