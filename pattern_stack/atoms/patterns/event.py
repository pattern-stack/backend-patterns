"""EventPattern base class for state-changing business entities.

EventPattern provides a foundation for entities that undergo state transitions
throughout their lifecycle (orders, rentals, tasks, invoices, etc.). It includes
automatic state machine validation, reference number generation, and audit trails.
"""

import uuid
from datetime import UTC, datetime
from typing import Any, TypeVar, cast

from sqlalchemy import DateTime, String
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.base import BasePattern

T = TypeVar("T", bound="EventPattern")


class InvalidStateTransitionError(Exception):
    """Raised when an invalid state transition is attempted."""

    def __init__(
        self,
        current_state: str,
        target_state: str,
        allowed: list[str],
        message: str | None = None,
    ):
        if message:
            super().__init__(message)
        else:
            super().__init__(
                f"Cannot transition from '{current_state}' to '{target_state}'. "
                f"Allowed transitions: {allowed}"
            )
        self.current_state = current_state
        self.target_state = target_state
        self.allowed = allowed


class StateTransitionHookError(Exception):
    """Raised when a state transition hook fails."""

    def __init__(self, hook_name: str, original_error: Exception):
        super().__init__(
            f"State transition hook '{hook_name}' failed: {original_error}"
        )
        self.hook_name = hook_name
        self.original_error = original_error


class EventPattern(BasePattern):
    """Base class for state-changing business entities.

    EventPattern extends BasePattern with:
    - State machine with transition validation
    - Reference number generation
    - Soft delete support
    - State transition hooks

    Example:
        >>> class Rental(EventPattern):
        ...     class Pattern:
        ...         reference_prefix = 'BKG'
        ...         states = {
        ...             'requested': ['confirmed', 'rejected'],
        ...             'confirmed': ['checked_in', 'cancelled'],
        ...         }
        ...
        ...     listing_id = Field(UUID, required=True)
        ...     guest_id = Field(UUID, required=True)
    """

    __abstract__ = True

    # EventPattern-specific columns
    # Note: id, created_at, updated_at are inherited from BasePattern

    @declared_attr
    def reference_number(cls) -> Mapped[str]:  # noqa: N805
        """Unique reference number for the entity."""
        return mapped_column(
            String(50),
            unique=True,
            nullable=False,
            index=True,
        )

    @declared_attr
    def state(cls) -> Mapped[str]:  # noqa: N805
        """Current state in the state machine."""
        return mapped_column(
            String(50),
            nullable=False,
            index=True,
        )

    @declared_attr
    def deleted_at(cls) -> Mapped[datetime | None]:  # noqa: N805
        """Timestamp when the record was soft deleted."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=True,
            default=None,
        )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize an EventPattern instance."""
        # Set initial state if not provided
        if "state" not in kwargs:
            pattern_config = getattr(self.__class__, "Pattern", None)
            if pattern_config and hasattr(pattern_config, "initial_state"):
                kwargs["state"] = pattern_config.initial_state
            else:
                # Default to first state in the states dict
                if pattern_config and hasattr(pattern_config, "states"):
                    kwargs["state"] = next(iter(pattern_config.states.keys()))
                else:
                    kwargs["state"] = "draft"

        # Generate reference number if not provided
        if "reference_number" not in kwargs:
            kwargs["reference_number"] = self._generate_reference_number()

        super().__init__(**kwargs)

    def _generate_reference_number(self) -> str:
        """Generate a reference number based on pattern configuration."""
        pattern_config = getattr(self.__class__, "Pattern", None)
        if not pattern_config:
            return f"REF-{uuid.uuid4().hex[:8].upper()}"

        # Get prefix from pattern config
        prefix = getattr(pattern_config, "reference_prefix", "REF")
        reset = getattr(pattern_config, "reference_reset", "yearly")

        # Generate based on reset period
        now = datetime.now(UTC)
        if reset == "yearly":
            period = f"{now.year}"
        elif reset == "monthly":
            period = f"{now.year}-{now.month:02d}"
        elif reset == "daily":
            period = f"{now.year}-{now.month:02d}-{now.day:02d}"
        else:  # never
            period = ""

        # Use UUID for uniqueness (in production this would be a sequence)
        sequence = uuid.uuid4().hex[:6].upper()

        if period:
            return f"{prefix}-{period}-{sequence}"
        return f"{prefix}-{sequence}"

    def transition_to(self, new_state: str) -> None:
        """Transition to a new state with validation.

        Args:
            new_state: Target state to transition to

        Raises:
            InvalidStateTransitionError: If transition is not allowed
            StateTransitionHookError: If a transition hook fails
        """
        current_state = str(self.state)

        # Get state machine from Pattern config
        pattern_config = getattr(self.__class__, "Pattern", None)
        if not pattern_config or not hasattr(pattern_config, "states"):
            # No state machine defined, allow any transition
            self.state = new_state
            return

        states = pattern_config.states
        if not states:
            # Empty state machine, allow any transition
            self.state = new_state
            return

        # Check if transition is allowed
        allowed_transitions = states.get(current_state, [])
        if new_state not in allowed_transitions:
            raise InvalidStateTransitionError(
                current_state=current_state,
                target_state=new_state,
                allowed=allowed_transitions,
            )

        # Call exit hook for current state
        exit_hook = getattr(self, f"on_exit_{current_state}", None)
        if exit_hook and callable(exit_hook):
            try:
                exit_hook()
            except Exception as e:
                raise StateTransitionHookError(f"on_exit_{current_state}", e) from e

        # Update state
        self.state = new_state

        # Call enter hook for new state
        enter_hook = getattr(self, f"on_enter_{new_state}", None)
        if enter_hook and callable(enter_hook):
            try:
                enter_hook()
            except Exception as e:
                raise StateTransitionHookError(f"on_enter_{new_state}", e) from e

    def can_transition_to(self, state: str) -> bool:
        """Check if transition to a state is allowed.

        Args:
            state: Target state to check

        Returns:
            True if transition is allowed, False otherwise
        """
        pattern_config = getattr(self.__class__, "Pattern", None)
        if not pattern_config or not hasattr(pattern_config, "states"):
            return True

        states = pattern_config.states
        if not states:
            return True

        allowed = states.get(str(self.state), [])
        return state in allowed

    def get_allowed_transitions(self) -> list[str]:
        """Get list of states this entity can transition to.

        Returns:
            List of allowed target states from current state
        """
        pattern_config = getattr(self.__class__, "Pattern", None)
        if not pattern_config or not hasattr(pattern_config, "states"):
            return []

        states = pattern_config.states
        return cast("list[str]", states.get(str(self.state), []))

    def soft_delete(self) -> None:
        """Mark the entity as deleted without removing from database."""
        self.deleted_at = datetime.now(UTC)

    def restore(self) -> None:
        """Restore a soft-deleted entity."""
        self.deleted_at = None

    @property
    def is_deleted(self) -> bool:
        """Check if entity is soft-deleted."""
        return self.deleted_at is not None

    def validate(self) -> None:
        """Validate the event pattern instance.

        Validates that the current state is valid according to the
        pattern's state machine configuration. If no states are defined,
        any state is considered valid.

        Raises:
            ValueError: If the current state is not in the allowed states
        """
        # Don't call super().validate() as it raises NotImplementedError

        # Validate state is in allowed states
        pattern_config = getattr(self.__class__, "Pattern", None)
        if pattern_config and hasattr(pattern_config, "states"):
            states = pattern_config.states
            if states:
                current_state = str(self.state)
                if current_state not in states:
                    # Check if it's the initial state that might not be in the states dict
                    initial_state = getattr(pattern_config, "initial_state", None)
                    if initial_state and current_state == initial_state:
                        # Initial state should be in the states dict
                        raise ValueError(
                            f"Initial state '{initial_state}' is not defined in the states dictionary. "
                            f"Available states: {list(states.keys())}"
                        )
                    raise ValueError(
                        f"Invalid state: {self.state}. Must be one of {list(states.keys())}"
                    )
