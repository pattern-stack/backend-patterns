"""Validation gate for GatedEventBus.

Provides predicate-based event validation.
"""

from collections.abc import Callable

from pattern_stack.atoms.shared.events.bus import Event
from pattern_stack.atoms.shared.events.gated import Gate, GateResult


class ValidationGate(Gate):
    """Validate events against a predicate.

    Simple sync gate - no async needed for validation logic.

    Example:
        # Validate order totals are positive
        gate = ValidationGate(
            name="order_validation",
            validator=lambda e: getattr(e, "total", 0) > 0,
            error_message="Invalid order total",
        )
        bus.add_gate(gate, priority=40)

        # Validate required fields
        gate = ValidationGate(
            name="required_fields",
            validator=lambda e: all(
                hasattr(e, f) for f in ["user_id", "action"]
            ),
            error_message="Missing required fields",
        )
    """

    def __init__(
        self,
        name: str,
        validator: Callable[[Event], bool],
        error_message: str = "Validation failed",
    ):
        """Initialize ValidationGate.

        Args:
            name: Unique identifier for this gate
            validator: Function that returns True if event is valid
            error_message: Human-readable message when validation fails
        """
        self._name = name
        self._validator = validator
        self._error = error_message

    @property
    def name(self) -> str:
        return self._name

    def check(self, event: Event) -> GateResult:
        """Validate event against predicate."""
        if self._validator(event):
            return GateResult.ALLOW
        return GateResult.BLOCK

    def get_block_reason(self, event: Event) -> str:
        return self._error
