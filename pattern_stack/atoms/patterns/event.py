"""EventPattern base class for state-changing business entities.

EventPattern provides a foundation for entities that undergo state transitions
throughout their lifecycle (orders, rentals, tasks, invoices, etc.). It includes
automatic state machine validation, reference number generation, and audit trails.
"""

import uuid
from datetime import UTC, datetime
from typing import Any, ClassVar, TypeVar

from sqlalchemy import DateTime, String, text
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.mixins import UUIDMixin
from pattern_stack.atoms.patterns.fields import Field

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


class EventPattern(UUIDMixin, Base):
    """Base class for state-changing business entities.

    EventPattern IS a SQLAlchemy model that provides:
    - State machine with transition validation
    - Reference number generation
    - Audit trail (created_at, updated_at, deleted_at)
    - Automatic service generation
    - Progressive enhancement support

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

    # Registry of all EventPattern subclasses
    _registry: ClassVar[dict[str, type["EventPattern"]]] = {}
    _services: ClassVar[dict[str, Any]] = {}

    # Core columns provided by EventPattern
    # Note: id is inherited from UUIDMixin for consistency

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
    def created_at(cls) -> Mapped[datetime]:  # noqa: N805
        """Timestamp when the record was created."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(UTC),
            server_default=text("CURRENT_TIMESTAMP"),
        )

    @declared_attr
    def updated_at(cls) -> Mapped[datetime]:  # noqa: N805
        """Timestamp when the record was last updated."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(UTC),
            onupdate=lambda: datetime.now(UTC),
            server_default=text("CURRENT_TIMESTAMP"),
        )

    @declared_attr
    def deleted_at(cls) -> Mapped[datetime | None]:  # noqa: N805
        """Timestamp when the record was soft deleted."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=True,
            default=None,
        )

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Process Field instances and register pattern when subclassed."""
        super().__init_subclass__(**kwargs)

        # Don't process abstract classes
        if cls.__dict__.get("__abstract__", False):
            return

        # Transform Field instances to Columns
        for attr_name in list(cls.__dict__.keys()):
            attr_value = getattr(cls, attr_name)
            if isinstance(attr_value, Field):
                # Transform Field to Column and set it
                column = attr_value.to_column(attr_name)
                setattr(cls, attr_name, column)

        # Register pattern if it has Pattern inner class
        if hasattr(cls, "Pattern"):
            cls._register_pattern()

    @classmethod
    def _register_pattern(cls) -> None:
        """Register this pattern and generate associated components."""
        # Skip if already registered
        if cls.__name__ in cls._registry:
            return

        # Register in the pattern registry
        cls._registry[cls.__name__] = cls

        # Get pattern configuration
        pattern_config = cls.Pattern if hasattr(cls, "Pattern") else None
        if not pattern_config:
            return

        # Set default state if not already set
        if hasattr(pattern_config, "initial_state") and not hasattr(
            cls, "_default_state"
        ):
            cls._default_state = pattern_config.initial_state

        # Generate and register service
        from pattern_stack.atoms.patterns.services import generate_event_service

        service_class = generate_event_service(cls)
        cls.service_class = service_class
        cls.service = service_class()
        cls._services[cls.__name__] = cls.service  # type: ignore[attr-defined]

    def __init__(self, **kwargs: Any) -> None:
        """Initialize an EventPattern instance."""
        super().__init__(**kwargs)

        # Set timestamps if not provided
        now = datetime.now(UTC)
        if not hasattr(self, "created_at") or self.created_at is None:
            self.created_at = now
        if not hasattr(self, "updated_at") or self.updated_at is None:
            self.updated_at = now

        # Set initial state if not provided
        if not hasattr(self, "state") or self.state is None:
            pattern_config = getattr(self, "Pattern", None)
            if pattern_config and hasattr(pattern_config, "initial_state"):
                self.state = pattern_config.initial_state
            else:
                # Default to first state in the states dict
                if pattern_config and hasattr(pattern_config, "states"):
                    self.state = next(iter(pattern_config.states.keys()))

        # Handle reference number generation
        if not hasattr(self, "reference_number") or self.reference_number is None:
            # For backward compatibility, generate a temporary reference
            # This will be replaced with a sequential one on save
            pattern_config = getattr(self, "Pattern", None)
            if pattern_config and getattr(
                pattern_config, "generate_temp_reference", True
            ):
                self.reference_number = self._generate_temp_reference()
            else:
                self.reference_number = None
            self._needs_reference_number = True
        else:
            self._needs_reference_number = False

    def _generate_temp_reference(self) -> str:
        """Generate a temporary reference number that follows the pattern format.

        This generates a reference that looks correct but uses UUID for uniqueness.
        It will be replaced with a proper sequential number when saved to database.

        The format follows the pattern configuration but adds more UUID characters
        (12 instead of 6) to reduce collision risk while maintaining the format.
        """
        pattern_config = getattr(self, "Pattern", None)
        if not pattern_config:
            return f"TEMP-{uuid.uuid4().hex[:12].upper()}"

        # Get prefix from pattern config
        prefix = getattr(pattern_config, "reference_prefix", "REF")
        reset = getattr(pattern_config, "reference_reset", "monthly")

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

        # Use 12 characters from UUID for very low collision probability
        # This provides 48 bits of randomness (~281 trillion combinations)
        sequence = uuid.uuid4().hex[:12].upper()

        if period:
            return f"{prefix}-{period}-{sequence}"
        return f"{prefix}-{sequence}"

    def _generate_reference_number(self) -> str:
        """Deprecated: Use _generate_temp_reference() instead."""
        return self._generate_temp_reference()

    @property
    def has_permanent_reference(self) -> bool:
        """Check if entity has a permanent reference number.

        Returns:
            False if reference is None or starts with PENDING-, True otherwise
        """
        if not self.reference_number:
            return False
        return not self.reference_number.startswith("PENDING-")

    async def ensure_reference_number(self, session: Any) -> None:
        """Ensure entity has a proper sequential reference number.

        This replaces any temporary reference with a database-backed sequential one.
        It's automatically called by EventService.create() and can be
        manually called when using the entity directly.

        Args:
            session: AsyncSession for database operations
        """
        if self._needs_reference_number:
            # Replace temporary or missing reference with sequential one
            await self.generate_reference_number_async(session)
            self._needs_reference_number = False

    async def generate_reference_number_async(self, session: Any) -> str:
        """Generate a sequential reference number using database sequences.

        This method provides proper sequential numbering with atomic increments
        and period-based resets. Use this in async contexts for production.

        Args:
            session: AsyncSession for database operations

        Returns:
            Sequential reference number (e.g., "INV-2024-01-0001")
        """
        from pattern_stack.atoms.patterns.sequences import (
            format_sequence_number,
            get_next_sequence,
        )

        pattern_config = getattr(self, "Pattern", None)
        if not pattern_config:
            # Fallback to UUID if no pattern config
            return str(uuid.uuid4())[:8].upper()

        # Get configuration
        prefix = getattr(pattern_config, "reference_prefix", "REF")
        reset = getattr(pattern_config, "reference_reset", "monthly")
        min_digits = getattr(pattern_config, "reference_min_digits", 4)

        # Calculate period based on reset setting
        now = datetime.now(UTC)
        if reset == "yearly":
            period = f"{now.year}"
        elif reset == "monthly":
            period = f"{now.year}-{now.month:02d}"
        elif reset == "daily":
            period = f"{now.year}-{now.month:02d}-{now.day:02d}"
        else:  # never
            period = ""

        try:
            # Get next sequence number atomically
            sequence_num = await get_next_sequence(session, prefix, period)

            # Format and return
            reference = format_sequence_number(prefix, period, sequence_num, min_digits)
            self.reference_number = reference
            return reference

        except Exception:
            # Fallback to UUID-based generation if sequence fails
            # This ensures the system remains operational
            return self._generate_reference_number()

    def validate_transition(self, target_state: str) -> None:
        """Validate that a state transition is allowed.

        Args:
            target_state: The state to transition to

        Raises:
            InvalidStateTransition: If the transition is not allowed
        """
        pattern_config = getattr(self, "Pattern", None)
        if not pattern_config or not hasattr(pattern_config, "states"):
            # No state machine defined, allow any transition
            return

        states = pattern_config.states
        current_state = self.state

        # Check if current state exists in state machine
        if current_state not in states:
            # State not in machine, possibly allow transition to initial state
            if (
                hasattr(pattern_config, "initial_state")
                and target_state == pattern_config.initial_state
            ):
                return
            raise InvalidStateTransitionError(current_state, target_state, [])

        # Get allowed transitions for current state
        allowed_transitions = states[current_state]

        # Check if current state is terminal (no allowed transitions)
        if not allowed_transitions:
            raise InvalidStateTransitionError(
                current_state,
                target_state,
                [],
                f"Cannot transition from terminal state '{current_state}'",
            )

        # Check if transition is allowed
        if target_state not in allowed_transitions:
            raise InvalidStateTransitionError(
                current_state, target_state, allowed_transitions
            )

    async def transition_to(self, target_state: str) -> None:
        """Transition to a new state with validation.

        Args:
            target_state: The state to transition to

        Raises:
            InvalidStateTransition: If the transition is not allowed
            StateTransitionHookError: If a transition hook fails
        """
        # Validate transition
        self.validate_transition(target_state)

        # Call exit hook for current state with error handling
        exit_method = f"on_exit_{self.state}"
        if hasattr(self, exit_method):
            try:
                await getattr(self, exit_method)()
            except Exception as e:
                raise StateTransitionHookError(exit_method, e) from e

        # Update state
        old_state = self.state
        self.state = target_state

        # Call enter hook for new state with error handling
        enter_method = f"on_enter_{target_state}"
        if hasattr(self, enter_method):
            try:
                await getattr(self, enter_method)()
            except Exception as e:
                # Rollback state change on enter hook failure
                self.state = old_state
                raise StateTransitionHookError(enter_method, e) from e

        # Update timestamp
        self.updated_at = datetime.now(UTC)

    def soft_delete(self) -> None:
        """Soft delete this entity by setting deleted_at timestamp."""
        self.deleted_at = datetime.now(UTC)

    def restore(self) -> None:
        """Restore a soft-deleted entity."""
        self.deleted_at = None

    @property
    def is_deleted(self) -> bool:
        """Check if this entity is soft deleted."""
        return self.deleted_at is not None

    def __repr__(self) -> str:
        """Return a string representation of the entity."""
        return f"{self.__class__.__name__}(id={self.id}, state={self.state}, ref={self.reference_number})"
