"""Abstract base contract for broadcast backends.

This contract defines the minimal async API that all broadcast backends must
implement. Broadcast backends handle pushing events to connected clients.
Each backend implements a specific transport mechanism (Redis pub/sub, WebSocket,
ElectricSQL streaming, etc.).

Follows the same pattern as atoms/cache/base.py.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any, Self

if TYPE_CHECKING:
    from types import TracebackType


# Type alias for broadcast handlers
BroadcastHandler = Callable[[str, dict[str, Any]], Awaitable[None]]


class BroadcastBackend(ABC):
    """Abstract base class for broadcast implementations.

    Broadcast backends push events to subscribers. Unlike cache backends,
    broadcasts are ephemeral - they're delivered once and not stored.
    """

    @abstractmethod
    async def broadcast(
        self,
        channel: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Broadcast an event to all subscribers of a channel.

        Args:
            channel: Channel name (typically entity type, e.g., 'order')
            event_type: Type of event (e.g., 'order.created')
            payload: Event data to broadcast
        """
        raise NotImplementedError

    @abstractmethod
    async def subscribe(
        self,
        channel: str,
        handler: BroadcastHandler,
    ) -> None:
        """Subscribe to events on a channel.

        Args:
            channel: Channel name to subscribe to
            handler: Async function to call when events are received.
                     Signature: async def handler(event_type: str, payload: dict) -> None
        """
        raise NotImplementedError

    @abstractmethod
    async def unsubscribe(self, channel: str) -> None:
        """Unsubscribe from a channel.

        Args:
            channel: Channel name to unsubscribe from
        """
        raise NotImplementedError

    @property
    @abstractmethod
    def supports_push(self) -> bool:
        """Whether this backend supports server-initiated push.

        Returns:
            True if backend can push to clients, False for polling-only
        """
        raise NotImplementedError

    async def health_check(self) -> bool:
        """Check if broadcast backend is healthy and accessible.

        Returns:
            True if backend is operational, False otherwise.
        """
        # Default implementation - subclasses should override for real checks
        return True

    @abstractmethod
    async def close(self) -> None:
        """Close connections and clean up resources."""
        raise NotImplementedError

    async def __aenter__(self) -> Self:
        """Enter async context manager.

        Returns:
            Self for use in async with statements.
        """
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager, closing connections."""
        await self.close()
