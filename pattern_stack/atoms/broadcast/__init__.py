"""Broadcast subsystem - provides event broadcasting with swappable backends.

This subsystem enables broadcasting events to connected clients using various
transport mechanisms (in-memory, Redis pub/sub, etc.). It follows the same
architectural pattern as the cache subsystem.

Public API:
- BroadcastBackend: abstract contract for broadcast backends
- BroadcastHandler: type alias for broadcast handler functions
- get_broadcast(): obtain the configured broadcast instance (singleton)
- reset_broadcast(): reset the singleton (primarily for tests)
- broadcast(): convenience function to broadcast an event

Example usage:
    from pattern_stack.atoms.broadcast import get_broadcast, broadcast

    # Using the singleton
    broadcaster = get_broadcast()
    await broadcaster.broadcast("order", "order.created", {"id": "123"})

    # Using convenience function
    await broadcast("order", "order.created", {"id": "123"})
"""

from __future__ import annotations

from typing import Any

from pattern_stack.atoms.broadcast.base import (
    BroadcastBackend,
    BroadcastHandler,
)
from pattern_stack.atoms.broadcast.channels import (
    Channel,
    InvalidChannelNameError,
    channel,
)
from pattern_stack.atoms.broadcast.factory import (
    get_broadcast,
    reset_broadcast,
)


async def broadcast(
    channel: str,
    event_type: str,
    payload: dict[str, Any],
) -> None:
    """Convenience function to broadcast an event.

    Args:
        channel: Channel name (typically entity type, e.g., 'order')
        event_type: Type of event (e.g., 'order.created')
        payload: Event data to broadcast
    """
    broadcaster = get_broadcast()
    await broadcaster.broadcast(channel, event_type, payload)


__all__ = [
    "BroadcastBackend",
    "BroadcastHandler",
    "Channel",
    "InvalidChannelNameError",
    "broadcast",
    "channel",
    "get_broadcast",
    "reset_broadcast",
]
