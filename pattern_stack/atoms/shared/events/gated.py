"""Gated Event Bus for Pattern Stack.

Provides priority-ordered event interception with blocking capability.
Extends EventBus with a gate chain - interceptors that can block or modify
events before they reach handlers.

Example:
    bus = GatedEventBus()

    # Add gates with priority (higher = runs first)
    bus.add_gate(SecurityGate(), priority=100)
    bus.add_gate(RateLimitGate(), priority=80)
    bus.add_gate(ValidationGate(), priority=40)

    # Subscribe handlers (normal EventBus API)
    @bus.subscribe("order.created")
    async def handle_order(event):
        print(f"Processing: {event}")

    # Publish - matching gates run first
    await bus.publish(OrderCreated(...))
"""

import asyncio
from abc import ABC, abstractmethod
from collections.abc import Awaitable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pattern_stack.atoms.shared.events.bus import Event, EventBus


class GateResult(Enum):
    """Result of a gate check.

    Gates return these values to control event flow:
    - ALLOW: Let event proceed to next gate and eventually handlers
    - BLOCK: Stop event, emit GateBlocked notification
    """

    ALLOW = "allow"
    BLOCK = "block"


class Gate(ABC):
    """Abstract base class for event gates.

    Gates are priority-ordered interceptors that can block or modify events
    before they reach handlers. Each gate defines:
    - name: Unique identifier for this gate
    - matches(): Which events this gate processes (default: all)
    - check(): Whether to allow, block, or modify the event
    - get_block_reason(): Human-readable reason for blocking

    Example:
        class SecurityGate(Gate):
            @property
            def name(self) -> str:
                return "security"

            def matches(self, event: Event) -> bool:
                return event.event_type.endswith(".intent")

            def check(self, event: Event) -> GateResult:
                if is_dangerous(event):
                    return GateResult.BLOCK
                return GateResult.ALLOW

            def get_block_reason(self, event: Event) -> str:
                return "Event blocked for security reasons"
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this gate."""
        ...

    def matches(self, event: Event) -> bool:
        """Return True if this gate should process the event.

        Override to filter which events this gate handles.
        Default: matches all events.
        """
        return True

    @abstractmethod
    def check(
        self, event: Event
    ) -> GateResult | Event | Awaitable[GateResult | Event]:
        """Check if event should be allowed.

        Can be sync or async - GatedEventBus handles both.

        Returns:
            GateResult.ALLOW - Let event proceed to next gate
            GateResult.BLOCK - Stop event, emit GateBlocked
            Event - Modified event (implicitly ALLOW)
        """
        ...

    def get_block_reason(self, event: Event) -> str:
        """Human-readable reason for blocking.

        Override to provide context-specific block reasons.
        """
        return f"Blocked by {self.name}"


@dataclass(frozen=True, kw_only=True)
class GateBlocked(Event):
    """Emitted when a gate blocks an event.

    Subscribe to this event for logging, metrics, user notification, etc.

    Attributes:
        original_event: The event that was blocked
        gate_name: Name of the gate that blocked the event
        reason: Human-readable reason for blocking
    """

    original_event: Event = field()
    gate_name: str = field()
    reason: str = field()

    @property
    def event_type(self) -> str:
        return "gate.blocked"


@dataclass
class GateEntry:
    """Internal gate registration with priority."""

    gate: Gate
    priority: int


class GatedEventBus(EventBus):
    """EventBus with priority-ordered gate chain.

    Extends EventBus to add gates - interceptors that can block
    or modify events before they reach handlers.

    Gate Matching:
        Each gate has a `matches(event)` method. Events are processed
        by all matching gates in priority order (highest first).

    Sync/Async Gates:
        Gate.check() can be sync or async - both are supported.

    Example:
        bus = GatedEventBus()

        # Add gates with priority
        bus.add_gate(SecurityGate(), priority=100)
        bus.add_gate(RateLimitGate(), priority=80)

        # Subscribe handlers (normal EventBus API)
        @bus.subscribe("order.created")
        async def handle_order(event):
            print(f"Processing: {event}")

        # Publish - matching gates run first
        await bus.publish(OrderCreated(...))
    """

    def __init__(self) -> None:
        super().__init__()
        self._gates: list[GateEntry] = []

    @property
    def gates(self) -> list[Gate]:
        """Get registered gates in priority order (read-only)."""
        return [entry.gate for entry in self._gates]

    def add_gate(self, gate: Gate, priority: int = 0) -> None:
        """Add gate with priority. Higher priority executes first.

        Args:
            gate: The gate to add
            priority: Execution priority (higher = runs first)
        """
        entry = GateEntry(gate=gate, priority=priority)
        self._gates.append(entry)
        self._gates.sort(key=lambda e: -e.priority)

    def remove_gate(self, gate: Gate) -> bool:
        """Remove gate from chain by reference.

        Args:
            gate: The gate instance to remove

        Returns:
            True if gate was found and removed, False otherwise.
        """
        for i, entry in enumerate(self._gates):
            if entry.gate is gate:
                self._gates.pop(i)
                return True
        return False

    def remove_gate_by_name(self, name: str) -> bool:
        """Remove gate from chain by name.

        Useful when you don't hold a reference to the gate.

        Args:
            name: The gate name to remove

        Returns:
            True if gate was found and removed, False otherwise.
        """
        for i, entry in enumerate(self._gates):
            if entry.gate.name == name:
                self._gates.pop(i)
                return True
        return False

    def clear_gates(self) -> None:
        """Clear all gates."""
        self._gates.clear()

    def get_gate_count(self) -> int:
        """Get number of registered gates."""
        return len(self._gates)

    def get_gate_by_name(self, name: str) -> Gate | None:
        """Get a gate by name.

        Args:
            name: The gate name to find

        Returns:
            The gate if found, None otherwise.
        """
        for entry in self._gates:
            if entry.gate.name == name:
                return entry.gate
        return None

    async def publish(self, event: Event) -> list[Any]:
        """Publish event through gate chain then to handlers.

        Process:
            1. Find all gates where gate.matches(event) is True
            2. Run matching gates in priority order (highest first)
            3. If any gate returns BLOCK, emit GateBlocked and stop
            4. If gate returns modified Event, use that for subsequent gates
            5. After all gates pass, publish to handlers via super().publish()

        Args:
            event: The event to publish

        Returns:
            List of handler results, or empty list if blocked
        """
        processed_event = event

        for entry in self._gates:
            if not entry.gate.matches(processed_event):
                continue

            # Support both sync and async check()
            if asyncio.iscoroutinefunction(entry.gate.check):
                result = await entry.gate.check(processed_event)
            else:
                result = entry.gate.check(processed_event)

            if result == GateResult.BLOCK:
                blocked = GateBlocked(
                    original_event=processed_event,
                    gate_name=entry.gate.name,
                    reason=entry.gate.get_block_reason(processed_event),
                )
                await super().publish(blocked)
                return []

            if isinstance(result, Event):
                processed_event = result

            # GateResult.ALLOW continues to next gate

        # All matching gates passed
        return await super().publish(processed_event)

    def clear(self) -> None:
        """Clear all handlers, middleware, and gates."""
        super().clear()
        self._gates.clear()
