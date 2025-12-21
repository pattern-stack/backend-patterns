"""Base gate implementations.

Provides common gate patterns for event filtering and blocking.
"""

from typing import Any

from pattern_stack.atoms.shared.events.bus import Event
from pattern_stack.atoms.shared.events.gated import Gate, GateResult


class EventTypeGate(Gate):
    """Gate that matches events by type pattern.

    Supports simple glob-style matching:
    - "order.*" matches "order.created", "order.updated"
    - "*.intent" matches "tool.call.intent", "api.intent"
    - "order.created" matches exactly

    Example:
        class ToolApprovalGate(EventTypeGate):
            def __init__(self):
                super().__init__("tool_approval", "*.intent")

            def check(self, event: Event) -> GateResult:
                if is_dangerous(event):
                    return GateResult.BLOCK
                return GateResult.ALLOW
    """

    def __init__(self, name: str, pattern: str):
        """Initialize EventTypeGate.

        Args:
            name: Unique identifier for this gate
            pattern: Event type pattern (supports * for prefix/suffix matching)
        """
        self._name = name
        self._pattern = pattern

    @property
    def name(self) -> str:
        return self._name

    def matches(self, event: Event) -> bool:
        """Check if event type matches the pattern."""
        if self._pattern.startswith("*"):
            return event.event_type.endswith(self._pattern[1:])
        if self._pattern.endswith("*"):
            return event.event_type.startswith(self._pattern[:-1])
        return event.event_type == self._pattern

    def check(self, event: Event) -> GateResult:
        """Default implementation: allow all matching events.

        Override this method to implement custom logic.
        """
        return GateResult.ALLOW


class BlocklistGate(Gate):
    """Block events with certain attribute values.

    Simple sync gate for blocking events based on attribute matching.

    Example:
        # Block events with dangerous tool names
        gate = BlocklistGate(
            blocked_values={"bash", "exec", "rm"},
            attr="tool_name",
        )
        bus.add_gate(gate, priority=100)
    """

    def __init__(
        self,
        blocked_values: set[Any],
        attr: str = "name",
        name: str = "blocklist",
    ):
        """Initialize BlocklistGate.

        Args:
            blocked_values: Set of values to block
            attr: Attribute name to check on events
            name: Unique identifier for this gate
        """
        self._blocked = blocked_values
        self._attr = attr
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def check(self, event: Event) -> GateResult:
        """Block if event attribute value is in blocklist."""
        value = getattr(event, self._attr, None)
        if value in self._blocked:
            return GateResult.BLOCK
        return GateResult.ALLOW

    def get_block_reason(self, event: Event) -> str:
        value = getattr(event, self._attr, None)
        return f"{self._attr}={value!r} is blocklisted"
