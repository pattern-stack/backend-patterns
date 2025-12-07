"""No-op broadcast backend.

This backend silently discards all broadcasts. Useful when broadcasting
is disabled or not needed (e.g., in certain test scenarios or batch processing).
"""

from __future__ import annotations

from typing import Any

from pattern_stack.atoms.broadcast.base import (
    BroadcastBackend,
    BroadcastHandler,
)
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


class NoopBroadcastBackend(BroadcastBackend):
    """No-op broadcast backend that discards all broadcasts."""

    def __init__(self) -> None:
        """Initialize no-op broadcast backend."""
        logger.debug("No-op broadcast backend initialized (broadcasting disabled)")

    async def broadcast(
        self,
        channel: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Discard broadcast (no-op).

        Args:
            channel: Channel name (ignored)
            event_type: Event type (ignored)
            payload: Event data (ignored)
        """
        logger.debug(f"No-op: discarding broadcast {event_type} to {channel}")

    async def subscribe(
        self,
        channel: str,
        handler: BroadcastHandler,
    ) -> None:
        """No-op subscribe (handler will never be called).

        Args:
            channel: Channel name (ignored)
            handler: Handler (ignored)
        """
        logger.debug(f"No-op: ignoring subscription to {channel}")

    async def unsubscribe(self, channel: str) -> None:
        """No-op unsubscribe.

        Args:
            channel: Channel name (ignored)
        """
        logger.debug(f"No-op: ignoring unsubscribe from {channel}")

    @property
    def supports_push(self) -> bool:
        """No-op backend does not support push."""
        return False

    async def health_check(self) -> bool:
        """No-op backend is always healthy."""
        return True

    async def close(self) -> None:
        """No-op close."""
        logger.debug("No-op broadcast backend closed")
