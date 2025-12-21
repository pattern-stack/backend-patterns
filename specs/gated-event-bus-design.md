# GatedEventBus Design Spec

**Version**: 1.0
**Status**: Draft
**Purpose**: Priority-ordered event interception with blocking capability

## Overview

`GatedEventBus` extends the base `EventBus` with a **gate chain** - priority-ordered interceptors that can block or modify events before they reach handlers. This is a generic pattern useful for:

- Agent systems (tool call approval)
- API gateways (rate limiting, auth)
- Workflow engines (validation, approval flows)
- Any system needing interruptible event processing

## Motivation

### The Problem

The base `EventBus` middleware has limitations for blocking patterns:

1. **No priority ordering** - middleware runs in addition order
2. **All-or-nothing** - applies to ALL events uniformly
3. **No easy removal** - hard to toggle interceptors dynamically
4. **No standard protocol** - each middleware has its own return semantics

### The Solution

A dedicated gate chain with:
- **Priority ordering** via categories (safety > rate limit > validation)
- **Selective application** - only "gated" events go through the chain
- **Clean lifecycle** - `add_gate()`, `remove_gate()`, `clear_gates()`
- **Standard protocol** - `GateResult.ALLOW`, `BLOCK`, or modified event

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         GatedEventBus                                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │  Gated Path (events matching gate predicates)                 │  │
│   │                                                               │  │
│   │  Event → [Gate 1] → [Gate 2] → [Gate 3] → handlers           │  │
│   │              │          │          │                          │  │
│   │           BLOCK? → emit GateBlocked + stop                    │  │
│   │              │                                                │  │
│   │           ALLOW → continue to next gate                       │  │
│   └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │  Normal Path (events not matching any gate)                   │  │
│   │                                                               │  │
│   │  Event → [Middleware...] → [Handlers...]                      │  │
│   └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│   Base EventBus middleware still available for all events            │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

## Gate Priorities

Gates execute by priority (highest first). Use integers directly or define domain-specific categories:

```python
# Option 1: Direct priority values
bus.add_gate(SecurityGate(), priority=100)
bus.add_gate(RateLimitGate(), priority=80)
bus.add_gate(ValidationGate(), priority=40)

# Option 2: Domain-specific categories (user-defined)
class GatePriority:
    """Example priority constants for an agent system."""
    SAFETY = 100      # Security, permissions
    RATE_LIMIT = 80   # Throttling, quotas
    APPROVAL = 60     # Human-in-loop
    VALIDATION = 40   # Business rules
    LOGGING = 20      # Audit (typically allow)
```

Within the same priority, gates execute in registration order.

## API Design

### Gate Protocol

```python
from abc import ABC, abstractmethod
from enum import Enum
from typing import Callable, Union

class GateResult(Enum):
    """Result of a gate check."""
    ALLOW = "allow"   # Let event through
    BLOCK = "block"   # Stop event, emit GateBlocked

class Gate(ABC):
    """Base class for event gates."""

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
    def check(self, event: Event) -> Union[GateResult, Event]:
        """Check if event should be allowed.

        Can be sync or async - GatedEventBus handles both.

        Returns:
            GateResult.ALLOW - Let event proceed to next gate
            GateResult.BLOCK - Stop event, emit GateBlocked
            Event - Modified event (implicitly ALLOW)
        """
        ...

    def get_block_reason(self, event: Event) -> str:
        """Human-readable reason for blocking."""
        return f"Blocked by {self.name}"
```

### GatedEventBus

```python
from pattern_stack.atoms.shared.events import EventBus, Event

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
        """Add gate with priority. Higher priority executes first."""
        entry = GateEntry(gate=gate, priority=priority)
        self._gates.append(entry)
        self._gates.sort(key=lambda e: -e.priority)

    def remove_gate(self, gate: Gate) -> bool:
        """Remove gate from chain by reference.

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

    async def publish(self, event: Event) -> list:
        """Publish event through gate chain then to handlers.

        1. Find all gates where gate.matches(event) is True
        2. Run matching gates in priority order
        3. If any gate returns BLOCK, emit GateBlocked and stop
        4. If gate returns modified Event, use that for subsequent gates
        5. After all gates pass, publish to handlers via super().publish()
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

            elif isinstance(result, Event):
                processed_event = result

            # GateResult.ALLOW continues to next gate

        # All matching gates passed
        return await super().publish(processed_event)
```

## Built-in Events

### GateBlocked

```python
@dataclass(frozen=True)
class GateBlocked(Event):
    """Emitted when a gate blocks an event.

    Subscribe to this for logging, metrics, user notification, etc.
    """
    original_event: Event
    gate_name: str
    reason: str

    @property
    def event_type(self) -> str:
        return "gate.blocked"
```

## Example Gates

### EventTypeGate (Match by type)

```python
class EventTypeGate(Gate):
    """Gate that matches events by type pattern."""

    def __init__(self, name: str, pattern: str):
        self._name = name
        self._pattern = pattern  # e.g., "order.*" or "*.intent"

    @property
    def name(self) -> str:
        return self._name

    def matches(self, event: Event) -> bool:
        # Simple glob matching
        if self._pattern.startswith("*"):
            return event.event_type.endswith(self._pattern[1:])
        if self._pattern.endswith("*"):
            return event.event_type.startswith(self._pattern[:-1])
        return event.event_type == self._pattern
```

### RateLimitGate

```python
from collections import defaultdict
from time import time

class RateLimitGate(Gate):
    """Throttle events by key."""

    def __init__(
        self,
        key_fn: Callable[[Event], str],
        limit: int = 60,
        window_seconds: int = 60,
    ):
        self._key_fn = key_fn
        self._limit = limit
        self._window = window_seconds
        self._calls: dict[str, list[float]] = defaultdict(list)

    @property
    def name(self) -> str:
        return "rate_limit"

    async def check(self, event: Event) -> GateResult:
        key = self._key_fn(event)
        now = time()
        cutoff = now - self._window

        # Clean old entries
        self._calls[key] = [t for t in self._calls[key] if t > cutoff]

        if len(self._calls[key]) >= self._limit:
            return GateResult.BLOCK

        self._calls[key].append(now)
        return GateResult.ALLOW

    def get_block_reason(self, event: Event) -> str:
        return f"Rate limit exceeded ({self._limit}/{self._window}s)"
```

### ValidationGate (Sync Example)

```python
class ValidationGate(Gate):
    """Validate events against a predicate. Sync - no async needed."""

    def __init__(
        self,
        name: str,
        validator: Callable[[Event], bool],
        error_message: str = "Validation failed",
    ):
        self._name = name
        self._validator = validator
        self._error = error_message

    @property
    def name(self) -> str:
        return self._name

    def check(self, event: Event) -> GateResult:  # Sync!
        if self._validator(event):
            return GateResult.ALLOW
        return GateResult.BLOCK

    def get_block_reason(self, event: Event) -> str:
        return self._error
```

### BlocklistGate (Simple Sync)

```python
class BlocklistGate(Gate):
    """Block events with certain attributes. Simple sync gate."""

    def __init__(self, blocked_values: set[str], attr: str = "name"):
        self._blocked = blocked_values
        self._attr = attr

    @property
    def name(self) -> str:
        return "blocklist"

    def check(self, event: Event) -> GateResult:
        value = getattr(event, self._attr, None)
        if value in self._blocked:
            return GateResult.BLOCK
        return GateResult.ALLOW

    def get_block_reason(self, event: Event) -> str:
        return f"{self._attr} is blocklisted"
```

## Usage Examples

### Agent Tool Approval

```python
# Define intent events
@dataclass(frozen=True)
class ToolCallIntent(Event):
    tool_name: str
    arguments: dict

    @property
    def event_type(self) -> str:
        return "tool.call.intent"

# Gate that matches intent events
class ToolApprovalGate(EventTypeGate):
    DANGEROUS = {"bash", "exec", "rm"}

    def __init__(self):
        super().__init__("tool_approval", "*.intent")

    async def check(self, event: Event) -> GateResult:
        if hasattr(event, "tool_name") and event.tool_name in self.DANGEROUS:
            return GateResult.BLOCK
        return GateResult.ALLOW

# Usage
bus = GatedEventBus()
bus.add_gate(ToolApprovalGate(), priority=100)

await bus.publish(ToolCallIntent(tool_name="read", arguments={}))  # OK
await bus.publish(ToolCallIntent(tool_name="bash", arguments={}))  # Blocked
```

### API Rate Limiting

```python
bus = GatedEventBus()
bus.add_gate(
    RateLimitGate(
        key_fn=lambda e: e.user_id,  # Rate limit per user
        limit=100,
        window_seconds=60,
    ),
    priority=80,
)
```

### Order Validation

```python
def validate_order(event: Event) -> bool:
    return hasattr(event, "total") and event.total > 0

bus = GatedEventBus()
bus.add_gate(
    ValidationGate("order_validation", validate_order, "Invalid order total"),
    priority=40,
)
```

## Implementation Plan

If implementing in pattern-stack:

### File Structure

```
pattern_stack/atoms/shared/events/
├── __init__.py           # Export GatedEventBus
├── bus.py                # Base EventBus (existing)
├── gated.py              # GatedEventBus, Gate, GateResult, GateBlocked
└── gates/                # Optional: reusable gates
    ├── __init__.py
    ├── rate_limit.py
    └── validation.py
```

### Implementation Checklist

1. `GateResult` enum (ALLOW, BLOCK)
2. `Gate` abstract base class
3. `GateBlocked` event
4. `GatedEventBus` class with:
   - `add_gate(gate, priority)`
   - `remove_gate(gate)` / `remove_gate_by_name(name)`
   - `clear_gates()`
   - `gates` property (read-only list)
   - Sync/async `check()` support
5. Unit tests for all components
6. Optional: `RateLimitGate`, `ValidationGate`, `BlocklistGate` utilities

## Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Gate matching | `gate.matches(event)` method | Flexible - gates control their own matching |
| Priority | Integer (higher = first) | Simple, matches handler priority pattern |
| Block notification | Emit `GateBlocked` event | Allows logging/metrics without coupling |
| Middleware coexistence | Inherited from base | Gates + middleware serve different purposes |
| Sync/async support | Auto-detect via `iscoroutinefunction` | Simple gates don't need async boilerplate |
| Gate inspection | `gates` property (read-only) | Debugging/testing without exposing internals |
| Removal by name | `remove_gate_by_name()` | Convenience when gate reference unavailable |

## Related

- Base EventBus: `atoms/shared/events/bus.py`
- Middleware methods: `add_middleware()`, `remove_middleware()`, `clear_middleware()`
