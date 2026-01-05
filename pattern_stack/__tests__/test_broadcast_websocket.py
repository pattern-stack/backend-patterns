"""Tests for WebSocket broadcast backend.

Tests cover:
- Connection/disconnection handling
- Subscribe/unsubscribe via JSON messages
- Broadcast delivery to subscribed clients
- Dead connection cleanup
"""

from __future__ import annotations

import contextlib

import pytest
from fastapi import FastAPI
from starlette.testclient import TestClient

from pattern_stack.atoms.broadcast.backends.websocket import WebSocketBroadcastBackend


class TestWebSocketBroadcastBackend:
    """Tests for WebSocketBroadcastBackend."""

    def test_init_creates_empty_connections(self) -> None:
        """Test that backend initializes with empty connection tracking."""
        backend = WebSocketBroadcastBackend()
        assert backend.get_total_connections() == 0
        assert backend.get_all_channels() == []

    def test_supports_push(self) -> None:
        """Test that WebSocket backend supports push."""
        backend = WebSocketBroadcastBackend()
        assert backend.supports_push is True

    @pytest.mark.asyncio
    async def test_health_check_always_true(self) -> None:
        """Test that health check returns True."""
        backend = WebSocketBroadcastBackend()
        assert await backend.health_check() is True

    @pytest.mark.asyncio
    async def test_close_clears_connections(self) -> None:
        """Test that close clears all connection tracking."""
        backend = WebSocketBroadcastBackend()
        # Add some mock data to verify it gets cleared
        backend._connections["test"] = set()
        backend._all_connections = set()
        await backend.close()
        assert backend.get_total_connections() == 0
        assert backend.get_all_channels() == []

    @pytest.mark.asyncio
    async def test_subscribe_unsubscribe_interface_methods(self) -> None:
        """Test that subscribe/unsubscribe interface methods are no-ops."""
        backend = WebSocketBroadcastBackend()

        # These should not raise, but also do nothing
        await backend.subscribe("test", lambda event_type, payload: None)  # type: ignore
        await backend.unsubscribe("test")

        # Nothing should be tracked
        assert backend.get_subscriber_count("test") == 0

    @pytest.mark.asyncio
    async def test_broadcast_no_subscribers_does_not_raise(self) -> None:
        """Test that broadcasting without subscribers doesn't raise."""
        backend = WebSocketBroadcastBackend()
        # Should not raise
        await backend.broadcast("nonexistent", "test_event", {"data": "value"})


class TestWebSocketBroadcastRouter:
    """Tests for WebSocket broadcast router integration."""

    @pytest.fixture
    def backend(self) -> WebSocketBroadcastBackend:
        """Create a WebSocket backend instance."""
        return WebSocketBroadcastBackend()

    @pytest.fixture
    def app(self, backend: WebSocketBroadcastBackend) -> FastAPI:
        """Create a FastAPI app with WebSocket router."""
        app = FastAPI()
        app.include_router(backend.get_router())
        return app

    @pytest.fixture
    def client(self, app: FastAPI) -> TestClient:
        """Create a test client."""
        return TestClient(app)

    def test_router_created_once(self, backend: WebSocketBroadcastBackend) -> None:
        """Test that get_router returns the same router instance."""
        router1 = backend.get_router()
        router2 = backend.get_router()
        assert router1 is router2

    def test_websocket_endpoint_exists(
        self, client: TestClient, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test that WebSocket endpoint accepts connections."""
        with client.websocket_connect("/ws/broadcast"):
            assert backend.get_total_connections() == 1

    def test_websocket_subscribe(
        self, client: TestClient, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test subscribing to channels via WebSocket."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            # Subscribe to channels
            websocket.send_json({"subscribe": ["order", "contact"]})

            # Give async processing a moment
            import time

            time.sleep(0.1)

            # Check subscriptions
            assert backend.get_subscriber_count("order") == 1
            assert backend.get_subscriber_count("contact") == 1

    def test_websocket_unsubscribe(
        self, client: TestClient, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test unsubscribing from channels via WebSocket."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            # Subscribe first
            websocket.send_json({"subscribe": ["order", "contact"]})
            import time

            time.sleep(0.1)

            # Then unsubscribe from one
            websocket.send_json({"unsubscribe": ["order"]})
            time.sleep(0.1)

            # Check subscriptions
            assert backend.get_subscriber_count("order") == 0
            assert backend.get_subscriber_count("contact") == 1

    def test_websocket_disconnect_cleanup(
        self, client: TestClient, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test that disconnection cleans up subscriptions."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["order"]})
            import time

            time.sleep(0.1)
            assert backend.get_subscriber_count("order") == 1

        # After disconnect
        import time

        time.sleep(0.1)
        assert backend.get_subscriber_count("order") == 0
        assert backend.get_total_connections() == 0

    def test_websocket_receive_broadcast(
        self, client: TestClient, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test receiving broadcast messages."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            # Subscribe to channel
            websocket.send_json({"subscribe": ["order"]})
            import time

            time.sleep(0.1)

            # Broadcast a message from another task
            import asyncio

            async def do_broadcast() -> None:
                await backend.broadcast(
                    "order",
                    "item_added",
                    {"entity_id": "123", "item": "burger"},
                )

            # Use asyncio.run() instead of get_event_loop() for Python 3.10+ compatibility
            asyncio.run(do_broadcast())

            # Receive the message
            data = websocket.receive_json()
            assert data["channel"] == "order"
            assert data["event"] == "item_added"
            assert data["payload"]["entity_id"] == "123"
            assert data["payload"]["item"] == "burger"

    def test_multiple_clients_same_channel(
        self, app: FastAPI, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test multiple clients subscribing to the same channel."""
        client1 = TestClient(app)
        client2 = TestClient(app)

        with client1.websocket_connect("/ws/broadcast") as ws1:
            with client2.websocket_connect("/ws/broadcast") as ws2:
                # Both subscribe to order channel
                ws1.send_json({"subscribe": ["order"]})
                ws2.send_json({"subscribe": ["order"]})
                import time

                time.sleep(0.1)

                assert backend.get_subscriber_count("order") == 2
                assert backend.get_total_connections() == 2

    def test_client_multiple_channels(
        self, client: TestClient, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test a client subscribing to multiple channels."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["order", "contact", "product"]})
            import time

            time.sleep(0.1)

            assert backend.get_subscriber_count("order") == 1
            assert backend.get_subscriber_count("contact") == 1
            assert backend.get_subscriber_count("product") == 1
            assert len(backend.get_all_channels()) == 3

    def test_invalid_subscribe_format_ignored(
        self, client: TestClient, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test that invalid subscribe formats are safely ignored."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            # Send invalid formats - should not raise
            websocket.send_json({"subscribe": "not_a_list"})  # Should be list
            websocket.send_json({"subscribe": [123, None]})  # Should be strings
            websocket.send_json({"other_key": "value"})  # No subscribe key
            import time

            time.sleep(0.1)

            # Nothing should be subscribed
            assert backend.get_total_connections() == 1
            assert len(backend.get_all_channels()) == 0


class TestWebSocketBroadcastDeadConnections:
    """Tests for dead connection handling."""

    @pytest.fixture
    def backend(self) -> WebSocketBroadcastBackend:
        """Create a WebSocket backend instance."""
        return WebSocketBroadcastBackend()

    @pytest.mark.asyncio
    async def test_dead_connection_cleanup_on_broadcast(
        self, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test that dead connections are cleaned up during broadcast."""
        from unittest.mock import AsyncMock, MagicMock

        # Create a mock websocket that fails on send
        mock_ws = MagicMock()
        mock_ws.send_json = AsyncMock(side_effect=Exception("Connection closed"))

        # Manually add to tracking
        backend._connections["order"] = {mock_ws}
        backend._all_connections.add(mock_ws)

        # Broadcast should handle the dead connection
        await backend.broadcast("order", "test", {"data": "value"})

        # Connection should be cleaned up
        assert backend.get_subscriber_count("order") == 0
        assert backend.get_total_connections() == 0

    @pytest.mark.asyncio
    async def test_partial_dead_connections(
        self, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test that only dead connections are removed, not healthy ones."""
        from unittest.mock import AsyncMock, MagicMock

        # Create one healthy and one dead mock websocket
        healthy_ws = MagicMock()
        healthy_ws.send_json = AsyncMock(return_value=None)

        dead_ws = MagicMock()
        dead_ws.send_json = AsyncMock(side_effect=Exception("Connection closed"))

        # Add both to tracking
        backend._connections["order"] = {healthy_ws, dead_ws}
        backend._all_connections.add(healthy_ws)
        backend._all_connections.add(dead_ws)

        # Broadcast
        await backend.broadcast("order", "test", {"data": "value"})

        # Only healthy connection should remain
        assert backend.get_subscriber_count("order") == 1
        assert backend.get_total_connections() == 1
        assert healthy_ws in backend._all_connections
        assert dead_ws not in backend._all_connections


class TestWebSocketBroadcastTestHelpers:
    """Tests for testing helper methods."""

    def test_get_subscriber_count_empty(self) -> None:
        """Test get_subscriber_count returns 0 for unknown channel."""
        backend = WebSocketBroadcastBackend()
        assert backend.get_subscriber_count("nonexistent") == 0

    def test_get_all_channels_empty(self) -> None:
        """Test get_all_channels returns empty list when no subscriptions."""
        backend = WebSocketBroadcastBackend()
        assert backend.get_all_channels() == []

    def test_get_total_connections_empty(self) -> None:
        """Test get_total_connections returns 0 when no connections."""
        backend = WebSocketBroadcastBackend()
        assert backend.get_total_connections() == 0


class TestWebSocketBroadcastConcurrency:
    """Tests for concurrent access patterns."""

    @pytest.fixture
    def backend(self) -> WebSocketBroadcastBackend:
        """Create a WebSocket backend instance."""
        return WebSocketBroadcastBackend()

    @pytest.fixture
    def app(self, backend: WebSocketBroadcastBackend) -> FastAPI:
        """Create a FastAPI app with WebSocket router."""
        app = FastAPI()
        app.include_router(backend.get_router())
        return app

    def test_concurrent_connections(
        self, app: FastAPI, backend: WebSocketBroadcastBackend
    ) -> None:
        """Test handling multiple concurrent WebSocket connections."""
        clients = [TestClient(app) for _ in range(5)]
        websockets = []

        try:
            # Connect all clients
            for client in clients:
                ws = client.websocket_connect("/ws/broadcast")
                ws.__enter__()
                websockets.append(ws)

            import time

            time.sleep(0.1)

            # All should be connected
            assert backend.get_total_connections() == 5

            # Subscribe all to same channel
            for ws in websockets:
                ws.send_json({"subscribe": ["shared"]})

            time.sleep(0.1)
            assert backend.get_subscriber_count("shared") == 5

        finally:
            # Clean up
            for ws in websockets:
                with contextlib.suppress(Exception):
                    ws.__exit__(None, None, None)
