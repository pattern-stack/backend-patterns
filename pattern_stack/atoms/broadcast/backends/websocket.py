"""WebSocket broadcast backend with integrated endpoint.

Provides:
1. BroadcastBackend implementation for publishing events
2. FastAPI router with WebSocket endpoint for client subscriptions

This backend is designed for real-time sync where frontend clients connect
via WebSocket and subscribe to channels. When services broadcast events,
all subscribed clients receive the messages.
"""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from pattern_stack.atoms.broadcast.base import (
    BroadcastBackend,
    BroadcastHandler,
)
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


class WebSocketBroadcastBackend(BroadcastBackend):
    """Broadcast backend that pushes to WebSocket clients.

    This backend maintains WebSocket connections from clients and broadcasts
    events to all clients subscribed to a given channel.

    Usage:
        backend = WebSocketBroadcastBackend()
        app.include_router(backend.get_router())

        # In service layer
        await backend.broadcast("order", "item_added", {"entity_id": "123"})

    WebSocket Protocol:
        Client sends:
            {"subscribe": ["order", "contact"]}
            {"unsubscribe": ["order"]}

        Server sends:
            {"channel": "order", "event": "item_added", "payload": {...}}
    """

    def __init__(self) -> None:
        """Initialize WebSocket broadcast backend."""
        # channel -> set of connected websockets
        self._connections: dict[str, set[WebSocket]] = {}
        # Track all websockets for cleanup
        self._all_connections: set[WebSocket] = set()
        # Lock for thread-safe connection management
        self._lock = asyncio.Lock()
        # Router is created lazily
        self._router: APIRouter | None = None

    def get_router(self) -> APIRouter:
        """Get FastAPI router with WebSocket endpoint.

        Returns:
            FastAPI APIRouter with /ws/broadcast endpoint
        """
        if self._router is None:
            self._router = self._create_router()
        return self._router

    def _create_router(self) -> APIRouter:
        """Create the FastAPI router with WebSocket endpoint."""
        router = APIRouter(prefix="/ws", tags=["broadcast"])

        @router.websocket("/broadcast")
        async def broadcast_websocket(websocket: WebSocket) -> None:
            """WebSocket endpoint for broadcast subscriptions.

            Protocol:
            - Client sends: {"subscribe": ["order", "contact"]}
            - Client sends: {"unsubscribe": ["order"]}
            - Server sends: {"channel": "order", "event": "item_added", "payload": {...}}
            """
            await websocket.accept()
            subscribed_channels: set[str] = set()

            async with self._lock:
                self._all_connections.add(websocket)

            try:
                while True:
                    data = await websocket.receive_json()

                    if "subscribe" in data:
                        channels = data["subscribe"]
                        if isinstance(channels, list):
                            for channel in channels:
                                if isinstance(channel, str):
                                    await self._add_subscription(
                                        websocket, channel, subscribed_channels
                                    )

                    if "unsubscribe" in data:
                        channels = data["unsubscribe"]
                        if isinstance(channels, list):
                            for channel in channels:
                                if isinstance(channel, str):
                                    await self._remove_subscription(
                                        websocket, channel, subscribed_channels
                                    )

            except WebSocketDisconnect:
                logger.debug("WebSocket client disconnected")
            except Exception as e:
                logger.warning(f"WebSocket error: {e}")
            finally:
                await self._cleanup_connection(websocket, subscribed_channels)

        return router

    async def _add_subscription(
        self,
        websocket: WebSocket,
        channel: str,
        subscribed_channels: set[str],
    ) -> None:
        """Add a websocket subscription to a channel.

        Args:
            websocket: The WebSocket connection
            channel: Channel name to subscribe to
            subscribed_channels: Set tracking this connection's subscriptions
        """
        async with self._lock:
            subscribed_channels.add(channel)
            if channel not in self._connections:
                self._connections[channel] = set()
            self._connections[channel].add(websocket)
        logger.debug(f"WebSocket subscribed to channel: {channel}")

    async def _remove_subscription(
        self,
        websocket: WebSocket,
        channel: str,
        subscribed_channels: set[str],
    ) -> None:
        """Remove a websocket subscription from a channel.

        Args:
            websocket: The WebSocket connection
            channel: Channel name to unsubscribe from
            subscribed_channels: Set tracking this connection's subscriptions
        """
        async with self._lock:
            subscribed_channels.discard(channel)
            if channel in self._connections:
                self._connections[channel].discard(websocket)
                if not self._connections[channel]:
                    del self._connections[channel]
        logger.debug(f"WebSocket unsubscribed from channel: {channel}")

    async def _cleanup_connection(
        self,
        websocket: WebSocket,
        subscribed_channels: set[str],
    ) -> None:
        """Clean up a disconnected websocket.

        Args:
            websocket: The disconnected WebSocket
            subscribed_channels: Channels this connection was subscribed to
        """
        async with self._lock:
            self._all_connections.discard(websocket)
            for channel in subscribed_channels:
                if channel in self._connections:
                    self._connections[channel].discard(websocket)
                    if not self._connections[channel]:
                        del self._connections[channel]
        logger.debug("WebSocket connection cleaned up")

    async def broadcast(
        self,
        channel: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Push event to all WebSocket clients subscribed to channel.

        Args:
            channel: Channel name to broadcast to
            event_type: Type of event (e.g., 'item_added')
            payload: Event data to broadcast
        """
        async with self._lock:
            connections = self._connections.get(channel, set()).copy()

        if not connections:
            logger.debug(f"No WebSocket subscribers for channel: {channel}")
            return

        message = {
            "channel": channel,
            "event": event_type,
            "payload": payload,
        }

        dead_connections: set[WebSocket] = set()

        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception as e:
                logger.debug(f"Failed to send to WebSocket: {e}")
                dead_connections.add(ws)

        # Clean up dead connections
        if dead_connections:
            async with self._lock:
                for ws in dead_connections:
                    self._all_connections.discard(ws)
                    if channel in self._connections:
                        self._connections[channel] -= dead_connections
                        if not self._connections[channel]:
                            del self._connections[channel]
            logger.debug(f"Cleaned up {len(dead_connections)} dead connection(s)")

        logger.debug(
            f"Broadcasted {event_type} to {len(connections) - len(dead_connections)} "
            f"WebSocket client(s) on channel {channel}"
        )

    async def subscribe(
        self,
        channel: str,
        handler: BroadcastHandler,
    ) -> None:
        """Not used for WebSocket backend - clients subscribe via WebSocket messages.

        This method is part of the BroadcastBackend interface but is not applicable
        for WebSocket backends where subscriptions come from client messages.

        Args:
            channel: Channel name (ignored)
            handler: Handler function (ignored)
        """
        # WebSocket clients subscribe via JSON messages, not this method

    async def unsubscribe(self, channel: str) -> None:
        """Not used for WebSocket backend - clients unsubscribe via WebSocket messages.

        This method is part of the BroadcastBackend interface but is not applicable
        for WebSocket backends where unsubscriptions come from client messages.

        Args:
            channel: Channel name (ignored)
        """
        # WebSocket clients unsubscribe via JSON messages, not this method

    @property
    def supports_push(self) -> bool:
        """WebSocket backend supports server-initiated push.

        Returns:
            Always True for WebSocket backend
        """
        return True

    async def health_check(self) -> bool:
        """Check if WebSocket backend is operational.

        Returns:
            Always True (WebSocket backend is always ready to accept connections)
        """
        return True

    async def close(self) -> None:
        """Close all WebSocket connections and clean up resources."""
        async with self._lock:
            connections = self._all_connections.copy()

        for ws in connections:
            try:
                await ws.close()
            except Exception as e:
                logger.debug(f"Error closing WebSocket: {e}")

        async with self._lock:
            self._connections.clear()
            self._all_connections.clear()

        logger.info("WebSocket broadcast backend closed")

    # Testing helpers

    def get_subscriber_count(self, channel: str) -> int:
        """Get number of subscribers for a channel (for testing).

        Args:
            channel: Channel name to check

        Returns:
            Number of subscribed WebSocket connections
        """
        return len(self._connections.get(channel, set()))

    def get_all_channels(self) -> list[str]:
        """Get all channels with subscribers (for testing).

        Returns:
            List of channel names with active subscriptions
        """
        return list(self._connections.keys())

    def get_total_connections(self) -> int:
        """Get total number of connected WebSocket clients (for testing).

        Returns:
            Total number of connected clients
        """
        return len(self._all_connections)
