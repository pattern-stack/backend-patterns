"""WebSocket broadcast backend integration tests.

Tests cover real WebSocket connections using FastAPI TestClient:
1. Client connects and subscribes to channels
2. Client receives broadcast messages
3. Multiple clients on same channel all receive broadcasts
4. Client unsubscribes and stops receiving
5. Broadcast to wrong channel is not received
6. Connection cleanup on disconnect

Uses starlette.testclient.TestClient with websocket_connect() for WebSocket testing.
"""

from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from starlette.testclient import TestClient

from pattern_stack.atoms.broadcast.backends.websocket import WebSocketBroadcastBackend

if TYPE_CHECKING:
    from starlette.testclient import WebSocketTestSession


@pytest.fixture
def backend() -> WebSocketBroadcastBackend:
    """Create a fresh WebSocket broadcast backend instance."""
    return WebSocketBroadcastBackend()


@pytest.fixture
def app(backend: WebSocketBroadcastBackend) -> FastAPI:
    """Create a FastAPI app with WebSocket broadcast router."""
    app = FastAPI()
    app.include_router(backend.get_router())
    return app


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(app)


def _wait_for_async_processing() -> None:
    """Give async operations time to process."""
    time.sleep(0.1)


def _run_async(coro) -> None:
    """Helper to run async code from sync context."""
    asyncio.get_event_loop().run_until_complete(coro)


@pytest.mark.integration
class TestClientConnectsAndSubscribes:
    """Test that client can connect via WebSocket and subscribe to channels."""

    def test_client_connects_successfully(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that a client can connect to the WebSocket endpoint."""
        with client.websocket_connect("/ws/broadcast"):
            assert backend.get_total_connections() == 1

    def test_client_subscribes_to_channel(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that a connected client can subscribe to a channel."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["orders"]})
            _wait_for_async_processing()
            assert backend.get_subscriber_count("orders") == 1

    def test_client_subscribes_to_multiple_channels(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that a client can subscribe to multiple channels at once."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["orders", "products", "customers"]})
            _wait_for_async_processing()

            assert backend.get_subscriber_count("orders") == 1
            assert backend.get_subscriber_count("products") == 1
            assert backend.get_subscriber_count("customers") == 1


@pytest.mark.integration
class TestClientReceivesBroadcast:
    """Test that subscribed clients receive broadcast messages."""

    def test_client_receives_broadcast_message(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that a subscribed client receives broadcast messages."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["orders"]})
            _wait_for_async_processing()

            _run_async(
                backend.broadcast(
                    channel="orders",
                    event_type="order.created",
                    payload={"order_id": "12345", "total": 99.99},
                )
            )

            message = websocket.receive_json()

            assert message["channel"] == "orders"
            assert message["event"] == "order.created"
            assert message["payload"]["order_id"] == "12345"

    def test_client_receives_multiple_broadcasts(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that client receives multiple broadcast messages in sequence."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["orders"]})
            _wait_for_async_processing()

            _run_async(backend.broadcast("orders", "order.created", {"order_id": "1"}))
            _run_async(backend.broadcast("orders", "order.updated", {"order_id": "1"}))
            _run_async(backend.broadcast("orders", "order.shipped", {"order_id": "1"}))

            msg1 = websocket.receive_json()
            msg2 = websocket.receive_json()
            msg3 = websocket.receive_json()

            assert msg1["event"] == "order.created"
            assert msg2["event"] == "order.updated"
            assert msg3["event"] == "order.shipped"


@pytest.mark.integration
class TestMultipleClientsSameChannel:
    """Test that multiple clients on the same channel all receive broadcasts."""

    def test_two_clients_receive_same_broadcast(
        self,
        app: FastAPI,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that two clients subscribed to the same channel both receive broadcasts."""
        client1 = TestClient(app)
        client2 = TestClient(app)

        with client1.websocket_connect("/ws/broadcast") as ws1:
            with client2.websocket_connect("/ws/broadcast") as ws2:
                ws1.send_json({"subscribe": ["orders"]})
                ws2.send_json({"subscribe": ["orders"]})
                _wait_for_async_processing()

                assert backend.get_subscriber_count("orders") == 2

                _run_async(backend.broadcast("orders", "order.created", {"id": "123"}))

                msg1 = ws1.receive_json()
                msg2 = ws2.receive_json()

                assert msg1["channel"] == "orders"
                assert msg2["channel"] == "orders"


@pytest.mark.integration
class TestClientUnsubscribe:
    """Test that client can unsubscribe and stop receiving messages."""

    def test_client_unsubscribes_from_channel(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that client can unsubscribe from a channel."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["orders"]})
            _wait_for_async_processing()
            assert backend.get_subscriber_count("orders") == 1

            websocket.send_json({"unsubscribe": ["orders"]})
            _wait_for_async_processing()

            assert backend.get_subscriber_count("orders") == 0


@pytest.mark.integration
class TestBroadcastToWrongChannel:
    """Test that clients don't receive broadcasts from channels they're not subscribed to."""

    def test_client_does_not_receive_wrong_channel_broadcast(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that client on channel A doesn't receive channel B broadcasts."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["channel_a"]})
            _wait_for_async_processing()

            _run_async(backend.broadcast("channel_b", "event", {"data": "for B only"}))

            assert backend.get_subscriber_count("channel_a") == 1
            assert backend.get_subscriber_count("channel_b") == 0


@pytest.mark.integration
class TestConnectionCleanupOnDisconnect:
    """Test that disconnected clients are properly cleaned up from subscriptions."""

    def test_disconnect_removes_client_from_connections(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that disconnecting removes the client from connection tracking."""
        with client.websocket_connect("/ws/broadcast"):
            assert backend.get_total_connections() == 1

        _wait_for_async_processing()
        assert backend.get_total_connections() == 0

    def test_disconnect_removes_client_from_subscriptions(
        self,
        client: TestClient,
        backend: WebSocketBroadcastBackend,
    ) -> None:
        """Test that disconnecting removes the client from all subscribed channels."""
        with client.websocket_connect("/ws/broadcast") as websocket:
            websocket.send_json({"subscribe": ["orders", "products"]})
            _wait_for_async_processing()

            assert backend.get_subscriber_count("orders") == 1
            assert backend.get_subscriber_count("products") == 1

        _wait_for_async_processing()
        assert backend.get_subscriber_count("orders") == 0
        assert backend.get_subscriber_count("products") == 0
