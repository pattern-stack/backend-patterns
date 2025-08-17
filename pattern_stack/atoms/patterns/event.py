"""EventPattern base class for state-changing business entities.

EventPattern provides a foundation for entities that undergo state transitions
throughout their lifecycle (orders, rentals, tasks, invoices, etc.). It includes
automatic state machine validation, reference number generation, and audit trails.
"""

import uuid
from datetime import UTC, datetime
from typing import Any, ClassVar, TypeVar

from pydantic import BaseModel
from pydantic import Field as PydanticField
from sqlalchemy import DateTime, String
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.db_pattern import DBPattern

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
    """Pure Python EventPattern for state-changing business entities.

    This is the pure pattern logic without database dependencies.
    Use DBEventPattern for database-enabled patterns.

    Provides:
    - State machine with transition validation
    - Reference number generation logic
    - State transition hooks
    - Business logic validation
    """

    class Config(BaseModel):
        """Default Pydantic schema for event patterns."""

        reference_number: str = PydanticField(
            ..., description="Unique reference number", max_length=50
        )
        state: str = PydanticField(
            ..., description="Current state in state machine", max_length=50
        )

    class Meta:
        """Pattern configuration."""

        abstract = True  # This is still abstract
        reference_prefix = "REF"
        reference_reset = "yearly"  # yearly, monthly, never
        states: ClassVar[dict[str, list[str]]] = {}  # State machine definition
        initial_state = "draft"

    def __init__(self, **data: Any) -> None:
        """Initialize with state machine setup."""
        # Set initial state if not provided
        meta = getattr(self.__class__, "Meta", None)
        if "state" not in data and meta:
            data["state"] = getattr(meta, "initial_state", "draft")

        # Generate reference number if not provided
        if "reference_number" not in data:
            data["reference_number"] = self._generate_temp_reference()

        super().__init__(**data)

    def _generate_temp_reference(self) -> str:
        """Generate a temporary reference number.

        Returns:
            Temporary reference like 'TEMP-123e4567'
        """
        meta = getattr(self.__class__, "Meta", None)
        prefix = getattr(meta, "reference_prefix", "REF") if meta else "REF"
        return f"TEMP-{prefix}-{uuid.uuid4().hex[:8].upper()}"

    def transition_to(self, new_state: str) -> None:
        """Transition to a new state with validation.

        Args:
            new_state: Target state to transition to

        Raises:
            InvalidStateTransitionError: If transition is not allowed
            StateTransitionHookError: If a transition hook fails
        """
        current_state: str = str(self.state)  # type: ignore[has-type]

        # Get state machine from Meta
        meta = getattr(self.__class__, "Meta", None)
        if not meta:
            # No state machine defined, allow any transition
            self.state = new_state
            return

        states = getattr(meta, "states", {})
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
        meta = getattr(self.__class__, "Meta", None)
        if not meta:
            return True

        states = getattr(meta, "states", {})
        if not states:
            return True

        allowed = states.get(self.state, [])
        return state in allowed

    def get_allowed_transitions(self) -> list[str]:
        """Get list of states this entity can transition to.

        Returns:
            List of allowed target states from current state
        """
        meta = getattr(self.__class__, "Meta", None)
        if not meta:
            return []

        states = getattr(meta, "states", {})
        return list(states.get(self.state, []))

    def validate(self) -> None:
        """Validate the event pattern instance."""
        # Validate state is in allowed states
        meta = getattr(self.__class__, "Meta", None)
        if meta:
            states = getattr(meta, "states", {})
            if states and self.state not in states:
                raise ValueError(
                    f"Invalid state: {self.state}. Must be one of {list(states.keys())}"
                )


class DBEventPattern(DBPattern):
    """Database-enabled EventPattern with SQLAlchemy support.

    Combines EventPattern logic with database support:
    - SQLAlchemy ORM mapping
    - State machine with transition validation
    - Reference number generation and persistence
    - Soft delete support

    Note: This doesn't inherit from EventPattern to avoid metaclass conflicts.
    It reimplements the necessary EventPattern functionality.
    """

    __abstract__ = True

    class Config(BaseModel):
        """Default Pydantic schema for event patterns."""

        reference_number: str = PydanticField(
            ..., description="Unique reference number", max_length=50
        )
        state: str = PydanticField(
            ..., description="Current state in state machine", max_length=50
        )

    class Meta:
        """Pattern configuration."""

        abstract = True  # This is still abstract
        reference_prefix = "REF"
        reference_reset = "yearly"  # yearly, monthly, never
        states: ClassVar[dict[str, list[str]]] = {}  # State machine definition
        initial_state = "draft"

    # EventPattern-specific columns
    # Note: These override auto-generation to ensure proper constraints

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
        """Soft delete timestamp."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=True,
            default=None,
        )

    def __init__(self, **data: Any) -> None:
        """Initialize with state machine setup and reference number generation."""
        # Set initial state if not provided
        meta = getattr(self.__class__, "Meta", None)
        if "state" not in data and meta:
            data["state"] = getattr(meta, "initial_state", "draft")

        # Generate permanent reference if needed
        if "reference_number" not in data or data.get(
            "reference_number", ""
        ).startswith("TEMP-"):
            data["reference_number"] = self._generate_permanent_reference()

        super().__init__(**data)

    def _generate_permanent_reference(self) -> str:
        """Generate a permanent reference number.

        This would typically use a sequence or other persistent counter.
        For now, returns a unique reference.

        Returns:
            Permanent reference like 'REF-2024-01-0001' (with month for monthly reset)
        """
        meta = getattr(self.__class__, "Meta", None)
        prefix = getattr(meta, "reference_prefix", "REF") if meta else "REF"
        reset = getattr(meta, "reference_reset", "yearly") if meta else "yearly"

        # In a real implementation, this would use get_next_sequence
        # For now, use timestamp-based reference
        now = datetime.now(UTC)

        if reset == "monthly":
            # Include month for monthly reset
            return f"{prefix}-{now.year}-{now.month:02d}-{uuid.uuid4().hex[:6].upper()}"
        # Just year for yearly or no reset
        return f"{prefix}-{now.year}-{uuid.uuid4().hex[:6].upper()}"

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

    def transition_to(self, new_state: str) -> None:
        """Transition to a new state with validation.

        Args:
            new_state: Target state to transition to

        Raises:
            InvalidStateTransitionError: If transition is not allowed
            StateTransitionHookError: If a transition hook fails
        """
        current_state: str = str(self.state)

        # Get state machine from Meta
        meta = getattr(self.__class__, "Meta", None)
        if not meta:
            # No state machine defined, allow any transition
            self.state = new_state
            return

        states = getattr(meta, "states", {})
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
        meta = getattr(self.__class__, "Meta", None)
        if not meta:
            return True

        states = getattr(meta, "states", {})
        if not states:
            return True

        allowed = states.get(self.state, [])
        return state in allowed

    def get_allowed_transitions(self) -> list[str]:
        """Get list of states this entity can transition to.

        Returns:
            List of allowed target states from current state
        """
        meta = getattr(self.__class__, "Meta", None)
        if not meta:
            return []

        states = getattr(meta, "states", {})
        return list(states.get(self.state, []))

    def validate(self) -> None:
        """Validate the event pattern instance."""
        # Validate state is in allowed states
        meta = getattr(self.__class__, "Meta", None)
        if meta:
            states = getattr(meta, "states", {})
            if states and self.state not in states:
                raise ValueError(
                    f"Invalid state: {self.state}. Must be one of {list(states.keys())}"
                )
