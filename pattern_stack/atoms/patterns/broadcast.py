"""Declarative configuration for pattern broadcasting.

This module provides BroadcastConfig, a dataclass for documenting what events
a pattern emits and which channel they go to. This is metadata only - it does
NOT automatically emit events. The service layer is responsible for actual
publishing.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BroadcastConfig:
    """Declarative configuration for pattern broadcasting.

    This is metadata that documents what events a pattern emits
    and which channel they go to. It does NOT automatically emit
    events - that remains the responsibility of the service layer.

    The service layer can read this config to determine where and
    what to publish:

        config = MyPattern.Pattern.broadcast
        if config.enabled:
            ch = channel(config.get_channel_name("MyPattern"))
            await ch.publish("completed", {...})

    Attributes:
        channel: Target channel name. If None, defaults to lowercase
            pattern name when get_channel_name() is called.
        events: List of event types this pattern may emit. This is
            documentation/validation metadata - the service layer
            decides what to actually publish.
        enabled: Kill switch for broadcasting. Service layer should
            check this before publishing.

    Examples:
        class Conversation(EventPattern):
            class Pattern:
                entity = "conversation"
                initial_state = "pending"

                broadcast = BroadcastConfig(
                    channel="agent",
                    events=["started", "completed", "failed"],
                )

        class Order(EventPattern):
            class Pattern:
                entity = "order"

                # Uses default channel name "order"
                broadcast = BroadcastConfig(
                    events=["created", "fulfilled", "cancelled"],
                )

        class InternalProcess(EventPattern):
            class Pattern:
                entity = "process"

                # Disabled broadcasting
                broadcast = BroadcastConfig(enabled=False)
    """

    channel: str | None = None
    events: list[str] = field(default_factory=list)
    enabled: bool = True

    def get_channel_name(self, pattern_name: str) -> str:
        """Get the channel name, defaulting to lowercase pattern name.

        Args:
            pattern_name: The pattern class name (e.g., "Conversation")

        Returns:
            Channel name to use for broadcasting.

        Examples:
            >>> config = BroadcastConfig(channel="agent")
            >>> config.get_channel_name("Conversation")
            'agent'

            >>> config = BroadcastConfig()
            >>> config.get_channel_name("Conversation")
            'conversation'
        """
        return self.channel or pattern_name.lower()

    def has_event(self, event_type: str) -> bool:
        """Check if an event type is declared in this config.

        This can be used for validation/logging to ensure only
        declared events are being published.

        Args:
            event_type: The event type to check.

        Returns:
            True if the event is in the events list, or if events
            list is empty (no restrictions).

        Examples:
            >>> config = BroadcastConfig(events=["created", "completed"])
            >>> config.has_event("created")
            True
            >>> config.has_event("deleted")
            False

            >>> config = BroadcastConfig()  # No events declared
            >>> config.has_event("anything")
            True
        """
        if not self.events:
            return True  # No restrictions if events list is empty
        return event_type in self.events
