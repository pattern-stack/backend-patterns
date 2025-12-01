"""EventPattern base class for state-changing business entities.

EventPattern provides a foundation for entities that undergo state transitions
throughout their lifecycle (orders, rentals, tasks, invoices, etc.). It includes
automatic state machine validation, reference number generation, audit trails,
and automatic event emission for state transitions and business events.

Note: Type information for this module is provided in the corresponding
event.pyi stub file for better type checking support via PEP 681.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, TypeVar, cast

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.context import get_current_user_id
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin
from pattern_stack.atoms.patterns.phases import (
    DEFAULT_PHASE,
    PHASE_STATUS_COLORS,
    StatePhase,
)
from pattern_stack.atoms.shared.events import (
    EventCategory,
    EventData,
    EventFilters,
    get_event_store,
    get_event_system,
)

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


class EventPattern(ReferenceNumberMixin, BasePattern):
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

    # Type annotations in event.pyi stub file
    # EventPattern-specific columns
    # Note: id, created_at, updated_at are inherited from BasePattern

    state = Field(
        str,
        max_length=50,
        required=True,
        index=True,
        description="Current state in the state machine",
        ui_label="Status",
        ui_type="status",
        ui_importance="primary",
        ui_sortable=True,
        ui_filterable=True,
    )

    deleted_at = Field(
        datetime,
        nullable=True,
        default=None,
        description="Timestamp when the record was soft deleted",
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

        super().__init__(**kwargs)

    @classmethod
    def get_state_phase(cls, state: str) -> StatePhase:
        """Get the semantic phase for a state.

        Looks up phase in Pattern.state_phases config.
        Falls back to DEFAULT_PHASE if not mapped.

        Args:
            state: The state to get the phase for

        Returns:
            StatePhase enum value
        """
        pattern_config = getattr(cls, "Pattern", None)
        if pattern_config:
            state_phases = getattr(pattern_config, "state_phases", {})
            if state in state_phases:
                phase_value = state_phases[state]
                if isinstance(phase_value, StatePhase):
                    return phase_value
                # Handle string values
                try:
                    return StatePhase(phase_value)
                except ValueError:
                    pass
        return DEFAULT_PHASE

    def transition_to(self, new_state: str) -> None:
        """Transition to a new state with validation and event emission.

        Args:
            new_state: Target state to transition to

        Raises:
            InvalidStateTransitionError: If transition is not allowed
            StateTransitionHookError: If a transition hook fails
        """
        current_state = str(self.state)

        # Get state machine from Pattern config
        pattern_config = getattr(self.__class__, "Pattern", None)

        # Check if we should emit state events
        emit_state_transitions = (
            getattr(pattern_config, "emit_state_transitions", True)
            if pattern_config
            else True
        )

        if not pattern_config or not hasattr(pattern_config, "states"):
            # No state machine defined, allow any transition
            old_state = self.state
            self.state = new_state

            # Emit state event if enabled
            if emit_state_transitions:
                self._emit_state_event_sync(old_state, new_state)
            return

        states = pattern_config.states
        if not states:
            # Empty state machine, allow any transition
            old_state = self.state
            self.state = new_state

            # Emit state event if enabled
            if emit_state_transitions:
                self._emit_state_event_sync(old_state, new_state)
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

        # Store old state for event
        old_state = self.state

        # Update state
        self.state = new_state

        # Emit state transition event if enabled
        if emit_state_transitions:
            self._emit_state_event_sync(old_state, new_state)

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

    def _emit_state_event_sync(self, old_state: str, new_state: str) -> None:
        """Emit a state transition event from sync context.

        This is called from transition_to which is synchronous.
        We use the unified EventSystem for emission.
        """
        pattern_config = getattr(self.__class__, "Pattern", None)
        entity = (
            getattr(pattern_config, "entity", self.__class__.__name__.lower())
            if pattern_config
            else self.__class__.__name__.lower()
        )

        # Get phases for old and new states
        phase_from = self.get_state_phase(old_state)
        phase_to = self.get_state_phase(new_state)

        # Build event data
        event_data = EventData(
            event_category=EventCategory.STATE,
            event_type=f"{entity}.state_changed",
            entity_type=self.__class__.__name__,
            entity_id=self.id,
            state_from=old_state,
            state_to=new_state,
            metadata={
                "allowed_next": self.get_allowed_transitions(),
                "reference_number": self.reference_number,
                "phase_from": phase_from.value,
                "phase_to": phase_to.value,
            },
            user_id=get_current_user_id(),
            timestamp=datetime.now(UTC),
            expires_at=self._calculate_event_expiry(),
        )

        # Add transition metadata if available
        if hasattr(self, "_transition_metadata"):
            event_data.metadata.update(self._transition_metadata)

        # Check for temporary overrides from service layer
        broadcast_override = getattr(self, "_broadcast_override", None)

        # Use unified system with pattern as source
        event_system = get_event_system()
        event_system.emit_sync(
            event_data,
            broadcast=broadcast_override,  # Service override if present
            source=self,  # Pattern config used as default
        )

    @classmethod
    def _calculate_event_expiry(cls) -> datetime | None:
        """Calculate event expiry based on retention policy."""
        pattern_config = getattr(cls, "Pattern", None)
        retention = (
            getattr(pattern_config, "event_retention", "90d")
            if pattern_config
            else "90d"
        )

        if retention == "forever":
            return None

        # Parse retention string (e.g., "90d", "7y", "30d")
        if retention.endswith("d"):
            days = int(retention[:-1])
            return datetime.now(UTC) + timedelta(days=days)
        if retention.endswith("y"):
            years = int(retention[:-1])
            return datetime.now(UTC) + timedelta(days=years * 365)
        # Default to 90 days if unparseable
        return datetime.now(UTC) + timedelta(days=90)

    async def emit_event(
        self,
        event_type: str,
        metadata: dict[str, Any] | None = None,
        persist: bool | None = None,
        broadcast: bool | None = None,
    ) -> None:
        """Emit a business event with optional overrides.

        Args:
            event_type: Type of event to emit (e.g., "rental.payment_authorized")
            metadata: Optional metadata to include with the event
            persist: Explicitly control storage (overrides Pattern.event_behavior)
            broadcast: Explicitly control broadcasting (overrides Pattern.event_behavior)

        Raises:
            ValueError: If event_type is not in Pattern.events list (if defined)
        """
        # Validate event type against allowed events
        pattern_config = getattr(self.__class__, "Pattern", None)
        if pattern_config and hasattr(pattern_config, "events"):
            allowed_events = pattern_config.events
            if allowed_events and event_type not in allowed_events:
                raise ValueError(
                    f"Event type '{event_type}' not allowed. "
                    f"Must be one of: {allowed_events}"
                )

        # Add transition metadata if available
        final_metadata = metadata or {}
        if hasattr(self, "_transition_metadata"):
            final_metadata = {**self._transition_metadata, **final_metadata}

        # Build event data
        event_data = EventData(
            event_category=EventCategory.BUSINESS,
            event_type=event_type,
            entity_type=self.__class__.__name__,
            entity_id=self.id,
            metadata=final_metadata,
            user_id=get_current_user_id(),
            timestamp=datetime.now(UTC),
            expires_at=self._calculate_event_expiry(),
        )

        # Use unified system
        event_system = get_event_system()
        await event_system.emit(
            event_data,
            persist=persist,
            broadcast=broadcast,
            source=self,  # Use our Pattern config as default
        )

    async def get_events(
        self,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        event_categories: list[EventCategory] | None = None,
    ) -> list[Any]:
        """Get all events for this entity.

        Args:
            from_date: Filter events after this date
            to_date: Filter events before this date
            event_categories: Filter by specific event categories

        Returns:
            List of events sorted by timestamp
        """
        event_store = get_event_store()

        # Build filters - EventFilters doesn't have event_categories param
        filters = EventFilters(
            entity_id=self.id,
            timestamp_from=from_date,
            timestamp_to=to_date,
        )

        # If specific categories requested, query each and combine
        if event_categories:
            all_events = []
            for category in event_categories:
                filters.event_category = category
                events = await event_store.query(filters)
                all_events.extend(events)

            # Sort by timestamp
            def get_timestamp(e: Any) -> datetime:
                if hasattr(e, "timestamp") and e.timestamp:
                    ts = e.timestamp
                    if isinstance(ts, datetime):
                        return ts
                return datetime.min.replace(tzinfo=UTC)

            all_events.sort(key=get_timestamp)
            return all_events

        return await event_store.query(filters)

    async def get_state_history(self) -> list[Any]:
        """Get state transition history for this entity.

        Returns:
            List of state transition events sorted by timestamp
        """
        return await self.get_events(event_categories=[EventCategory.STATE])

    async def get_business_events(
        self, event_types: list[str] | None = None
    ) -> list[Any]:
        """Get business events for this entity.

        Args:
            event_types: Filter by specific event types

        Returns:
            List of business events sorted by timestamp
        """
        events = await self.get_events(event_categories=[EventCategory.BUSINESS])

        # Filter by event types if specified
        if event_types:
            events = [e for e in events if e.event_type in event_types]

        return events

    async def get_timeline(self) -> list[Any]:
        """Get complete timeline of all events for this entity.

        Returns:
            List of all events (changes, states, business) sorted by timestamp in chronological order (oldest first)
        """
        event_store = get_event_store()

        # Build filters with explicit chronological order (oldest first)
        filters = EventFilters(
            entity_id=self.id,
            order_by="timestamp",
            order_desc=False,  # Ascending order for chronological timeline
        )

        return await event_store.query(filters)

    @classmethod
    def _enrich_field_metadata(
        cls, fields: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Enrich field metadata with phase information.

        Injects statusColors mapping into the state field's format,
        derived from the state_phases configuration.

        Args:
            fields: List of field metadata dicts from introspection

        Returns:
            Enriched field metadata list
        """
        pattern_config = getattr(cls, "Pattern", None)
        if not pattern_config:
            return fields

        states = getattr(pattern_config, "states", {})
        state_phases = getattr(pattern_config, "state_phases", {})

        if not states:
            return fields

        # Build state → color mapping
        status_colors: dict[str, str] = {}
        for state_name in states:
            phase = state_phases.get(state_name, DEFAULT_PHASE)
            if isinstance(phase, str):
                try:
                    phase = StatePhase(phase)
                except ValueError:
                    phase = DEFAULT_PHASE
            status_colors[state_name] = PHASE_STATUS_COLORS[phase]

        # Inject into state field
        for field in fields:
            if field.get("field") == "state":
                if "format" not in field:
                    field["format"] = {}
                field["format"]["statusColors"] = status_colors
                break

        return fields
