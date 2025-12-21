"""Reusable gates for GatedEventBus.

This module provides common gate implementations for typical use cases:

- EventTypeGate: Match events by type pattern (glob-style)
- RateLimitGate: Throttle events by key with sliding window
- ValidationGate: Validate events against a predicate
- BlocklistGate: Block events with certain attribute values

Example:
    from pattern_stack.atoms.shared.events import GatedEventBus
    from pattern_stack.atoms.shared.events.gates import (
        RateLimitGate,
        ValidationGate,
    )

    bus = GatedEventBus()

    # Rate limit per user
    bus.add_gate(
        RateLimitGate(
            key_fn=lambda e: e.user_id,
            limit=100,
            window_seconds=60,
        ),
        priority=80,
    )

    # Validate order totals
    bus.add_gate(
        ValidationGate(
            name="order_validation",
            validator=lambda e: getattr(e, "total", 0) > 0,
            error_message="Invalid order total",
        ),
        priority=40,
    )
"""

from pattern_stack.atoms.shared.events.gates.base import (
    BlocklistGate,
    EventTypeGate,
)
from pattern_stack.atoms.shared.events.gates.rate_limit import RateLimitGate
from pattern_stack.atoms.shared.events.gates.validation import ValidationGate

__all__ = [
    "BlocklistGate",
    "EventTypeGate",
    "RateLimitGate",
    "ValidationGate",
]
