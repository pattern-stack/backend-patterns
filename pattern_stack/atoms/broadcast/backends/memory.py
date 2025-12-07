"""In-memory broadcast backend for testing.

This backend stores subscribers in-process and broadcasts directly to handlers.
Suitable for testing and single-instance deployments where real-time push
between separate processes is not needed.
"""

from __future__ import annotations

from typing import Any

from pattern_stack.atoms.broadcast.base import (
    BroadcastBackend,
    BroadcastHandler,
)
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


class MemoryBroadcastBackend(BroadcastBackend):
    """In-memory broadcast backend for testing."""

    def __init__(self) -> None:
        """Initialize in-memory broadcast backend."""
        self._subscriptions: dict[str, list[BroadcastHandler]] = {}

    async def broadcast(
        self,
        channel: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Broadcast event to in-memory subscribers.

        Args:
            channel: Channel name to broadcast to
            event_type: Type of event being broadcast
            payload: Event data
        """
        handlers = self._subscriptions.get(channel, [])

        if not handlers:
            logger.debug(f"No subscribers for channel {channel}")
            return

        for handler in handlers:
            try:
                await handler(event_type, payload)
            except Exception as e:
                logger.error(f"Error in broadcast handler for {channel}: {e}")

        logger.debug(
            f"Broadcasted {event_type} to {len(handlers)} subscriber(s) on {channel}"
        )

    async def subscribe(
        self,
        channel: str,
        handler: BroadcastHandler,
    ) -> None:
        """Subscribe handler to channel.

        Multiple handlers can be subscribed to the same channel.
        All handlers will receive broadcasts to that channel.

        Args:
            channel: Channel name to subscribe to
            handler: Async function to call on events

        Note:
            Use unsubscribe() to remove ALL handlers for a channel.
        """
        if channel not in self._subscriptions:
            self._subscriptions[channel] = []
        self._subscriptions[channel].append(handler)
        logger.debug(f"Subscribed to channel {channel}")

    async def unsubscribe(self, channel: str) -> None:
        """Remove ALL handlers for a channel.

        This removes every handler subscribed to the channel, not just
        a specific one. To stop receiving events, call this once per channel.

        Args:
            channel: Channel name to unsubscribe from
        """
        self._subscriptions.pop(channel, None)
        logger.debug(f"Unsubscribed from channel {channel}")

    @property
    def supports_push(self) -> bool:
        """Memory backend supports push within the same process."""
        return True

    async def health_check(self) -> bool:
        """Memory backend is always healthy."""
        return True

    async def close(self) -> None:
        """Clear all subscriptions."""
        self._subscriptions.clear()
        logger.debug("Memory broadcast backend closed")

    # Testing helpers

    def get_subscriber_count(self, channel: str) -> int:
        """Get number of subscribers for a channel (for testing).

        Args:
            channel: Channel name to check

        Returns:
            Number of subscribed handlers
        """
        return len(self._subscriptions.get(channel, []))

    def get_all_channels(self) -> list[str]:
        """Get all channels with subscribers (for testing).

        Returns:
            List of channel names
        """
        return list(self._subscriptions.keys())
