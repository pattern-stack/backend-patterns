"""Channel abstraction for named, isolated event channels.

Channels are lightweight wrappers that route events through a broadcast
backend using channel names. They provide isolated event namespaces
within an application.

Thread Safety:
    Channel objects are immutable (frozen dataclass) and safe to share across
    threads. The publish() and subscribe() methods delegate to the underlying
    broadcast backend, which handles its own thread/async safety.

Design:
    This module is part of the broadcast subsystem alongside:
    - BroadcastConfig: Declarative metadata for pattern broadcasting
    - EventSystem: Unified facade with dependency injection for bus/store

    Channels handle the "where" (routing), BroadcastConfig handles the "what"
    (metadata), and EventSystem handles the "how" (persistence + broadcast).

Example:
    # Create domain-specific channels
    agent_channel = channel("agent")
    trading_channel = channel("trading")

    # Publish events
    await agent_channel.publish("conversation.completed", {
        "conversation_id": "conv_123",
    })

    # Subscribe to events
    async def on_agent_event(event_type: str, payload: dict):
        if event_type == "conversation.completed":
            print(f"Done: {payload['conversation_id']}")

    await agent_channel.subscribe(on_agent_event)

    # With custom backend (for testing or isolation)
    from pattern_stack.atoms.broadcast import InMemoryBroadcastBackend
    test_backend = InMemoryBroadcastBackend()
    test_channel = channel("test", backend=test_backend)
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pattern_stack.atoms.broadcast.base import BroadcastBackend

BroadcastHandler = Callable[[str, dict[str, Any]], Awaitable[None]]

# Channel name validation: alphanumeric, underscores, hyphens, dots
# No colons (reserved for future tenant scoping)
CHANNEL_NAME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_.\-]*$")


class InvalidChannelNameError(ValueError):
    """Raised when a channel name contains invalid characters."""


@dataclass(frozen=True)
class Channel:
    """A named broadcast channel.

    Channels are lightweight, ephemeral wrappers that route events through
    a broadcast backend using the channel name. By default, channels use
    the global broadcast backend, but a custom backend can be injected
    for testing or isolation.

    Multiple calls to channel() with the same name and backend create
    equivalent Channel objects that route to the same logical channel.

    Channels are frozen dataclasses, so two channels with the same name
    are equal: channel("agent") == channel("agent")

    Attributes:
        name: Channel identifier used for routing events.
        _backend: Optional injected backend. If None, uses global singleton.
    """

    name: str
    _backend: BroadcastBackend | None = field(default=None, repr=False, compare=False)

    def _get_backend(self) -> BroadcastBackend:
        """Get the backend to use (injected or global singleton)."""
        if self._backend is not None:
            return self._backend
        from pattern_stack.atoms.broadcast import get_broadcast

        return get_broadcast()

    async def publish(self, event_type: str, payload: dict[str, Any]) -> None:
        """Publish an event to this channel.

        Events are broadcast to all subscribers of this channel. If the
        broadcast backend is unavailable, this method raises an exception
        (fail-fast rather than silent failure).

        Args:
            event_type: Event identifier (e.g., "conversation.completed")
            payload: Event data dictionary

        Raises:
            BroadcastError: If publishing fails
        """
        backend = self._get_backend()
        await backend.broadcast(self.name, event_type, payload)

    async def subscribe(self, handler: BroadcastHandler) -> None:
        """Subscribe to all events on this channel.

        The handler receives all events published to this channel.
        Filtering by event_type should be done within the handler.

        Args:
            handler: Async function(event_type: str, payload: dict) called
                for each event on this channel.
        """
        backend = self._get_backend()
        await backend.subscribe(self.name, handler)


def channel(
    name: str,
    *,
    backend: BroadcastBackend | None = None,
) -> Channel:
    """Create a named channel for event publishing and subscribing.

    Channels provide isolated event namespaces within an application.
    Events published to one channel are only received by subscribers
    of that same channel.

    Channel names must:
    - Start with a letter
    - Contain only alphanumeric characters, underscores, hyphens, or dots
    - Not contain colons (reserved for future use)

    Examples:
        # Create domain-specific channels
        agent_channel = channel("agent")
        trading_channel = channel("trading")

        # Publish events
        await agent_channel.publish("conversation.completed", {
            "conversation_id": "conv_123",
        })

        # Subscribe to events
        async def on_agent_event(event_type: str, payload: dict):
            if event_type == "conversation.completed":
                print(f"Done: {payload['conversation_id']}")

        await agent_channel.subscribe(on_agent_event)

        # Channels with same name are equal
        assert channel("agent") == channel("agent")  # True

        # With custom backend (for testing or isolation)
        from pattern_stack.atoms.broadcast import InMemoryBroadcastBackend
        test_backend = InMemoryBroadcastBackend()
        test_channel = channel("test", backend=test_backend)

    Args:
        name: Channel identifier (e.g., "agent", "trading", "system")
        backend: Optional broadcast backend. If None, uses global singleton.

    Returns:
        Channel instance for publishing and subscribing.

    Raises:
        InvalidChannelNameError: If name contains invalid characters.
    """
    if not CHANNEL_NAME_PATTERN.match(name):
        raise InvalidChannelNameError(
            f"Invalid channel name '{name}'. Channel names must start with a letter "
            f"and contain only alphanumeric characters, underscores, hyphens, or dots. "
            f"Colons are reserved for future use."
        )
    return Channel(name=name, _backend=backend)
