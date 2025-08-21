"""BasePattern abstract class for all Pattern Stack patterns.

BasePattern provides the common foundation that all patterns inherit from,
including core fields, pattern registration, service generation hooks,
and automatic change tracking for audit trails.
"""

import json
import re
import threading
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import DateTime, event, inspect, text
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.mixins import UUIDMixin
from pattern_stack.atoms.events.factory import get_event_store
from pattern_stack.atoms.events.types import EventCategory, EventData, EventFilters
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


class BasePattern(UUIDMixin, Base):
    """Abstract base class for all Pattern Stack patterns.

    BasePattern provides the core functionality shared by all patterns:
    - Common fields (id via UUIDMixin, created_at, updated_at)
    - Pattern registration and service generation
    - Field processing (transforms Field instances to SQLAlchemy columns)
    - Pattern configuration processing

    Each pattern type (EventPattern, CatalogPattern, etc.) extends this
    base and adds its specific behavior.

    Example:
        >>> class MyPattern(BasePattern):
        ...     class Pattern:
        ...         entity = "my_entity"
        ...         features = ["audit", "validation"]
        ...
        ...     name = Field(str, required=True)
    """

    __abstract__ = True

    # Registry of all pattern subclasses with thread safety
    _registry: ClassVar[dict[str, type["BasePattern"]]] = {}
    _services: ClassVar[dict[str, Any]] = {}
    _registry_lock: ClassVar[threading.Lock] = threading.Lock()

    # Core columns provided by BasePattern
    # Note: id is inherited from UUIDMixin for consistency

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

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Process Field instances, register pattern, and set up change tracking."""
        super().__init_subclass__(**kwargs)

        # Don't process abstract classes
        if cls.__dict__.get("__abstract__", False):
            return

        # Transform Field instances to Columns
        for attr_name in list(vars(cls).keys()):
            attr_value = getattr(cls, attr_name)
            if isinstance(attr_value, Field):
                # Transform Field to Column and set it
                column = attr_value.to_column(attr_name)
                setattr(cls, attr_name, column)

        # Register pattern if it has Pattern inner class
        if hasattr(cls, "Pattern"):
            cls._register_pattern()

        # Set up event listeners for timestamp initialization
        @event.listens_for(cls, "init")
        def init_timestamps(target: Any, args: Any, kwargs: dict[str, Any]) -> None:
            """Initialize timestamps if not provided."""
            current_time = datetime.now(UTC)
            if target.created_at is None:
                target.created_at = current_time
            if target.updated_at is None:
                target.updated_at = current_time

        # Set up change tracking if enabled
        if cls._should_track_changes():
            cls._setup_change_tracking()

    @classmethod
    def _register_pattern(cls) -> None:
        """Register this pattern and generate associated components."""
        with cls._registry_lock:
            # Skip if already registered
            if cls.__name__ in cls._registry:
                logger.warning(
                    f"Pattern '{cls.__name__}' is already registered. "
                    "Skipping duplicate registration."
                )
                return

            # Register in the pattern registry
            cls._registry[cls.__name__] = cls

        # Validate pattern configuration
        cls._validate_pattern_config()

        # Get pattern configuration
        pattern_config = cls.Pattern.__dict__ if hasattr(cls, "Pattern") else {}

        # Auto-generate table name if not set
        if not hasattr(cls, "__tablename__"):
            entity = pattern_config.get("entity", cls.__name__.lower())
            cls.__tablename__ = f"{entity}s"

        # TODO: Generate service class
        # TODO: Generate schemas
        # TODO: Generate API endpoints

    @classmethod
    def _validate_pattern_config(cls) -> None:
        """Validate the Pattern inner class configuration.

        Raises:
            ValueError: If Pattern config is invalid
        """
        if not hasattr(cls, "Pattern"):
            return

        pattern_config = cls.Pattern

        # Validate entity attribute if present
        if hasattr(pattern_config, "entity"):
            if not isinstance(pattern_config.entity, str):
                raise ValueError(
                    f"Pattern.entity must be a string, got {type(pattern_config.entity).__name__}"
                )
            if not pattern_config.entity:
                raise ValueError("Pattern.entity cannot be empty")

        # Validate features if present
        if hasattr(pattern_config, "features"):
            if not isinstance(pattern_config.features, (list, tuple)):
                raise ValueError(
                    f"Pattern.features must be a list or tuple, got {type(pattern_config.features).__name__}"
                )
            for feature in pattern_config.features:
                if not isinstance(feature, str):
                    raise ValueError(
                        f"Pattern.features must contain only strings, found {type(feature).__name__}"
                    )

        # Validate change tracking configuration if present
        if hasattr(pattern_config, "track_changes_fields") and not isinstance(
            pattern_config.track_changes_fields, (list, tuple)
        ):
            raise ValueError("Pattern.track_changes_fields must be a list or tuple")

        if hasattr(pattern_config, "track_changes_exclude") and not isinstance(
            pattern_config.track_changes_exclude, (list, tuple)
        ):
            raise ValueError("Pattern.track_changes_exclude must be a list or tuple")

    @property
    def pattern_type(self) -> str:
        """Return the pattern type name (e.g., 'event', 'catalog')."""
        name = self.__class__.__name__.replace("Pattern", "")
        # Remove any unique suffix added by pattern_factory (8 hex chars after underscore)
        # Use regex to ensure we only match test-generated UUID suffixes
        pattern = r"_[a-f0-9]{8}$"
        if re.search(pattern, name):
            name = re.sub(pattern, "", name)
        return name.lower()

    def __repr__(self) -> str:
        """Return string representation of the pattern instance."""
        return f"{self.__class__.__name__}(id={self.id}, type={self.pattern_type})"

    def validate(self) -> None:
        """Validate the pattern instance.

        Override this method in subclasses to add custom validation logic.
        This is called automatically before save operations.

        Raises:
            NotImplementedError: If not overridden in subclass
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement validate() method"
        )

    # ============================================================================
    # Change Tracking Implementation
    # ============================================================================

    @classmethod
    def _should_track_changes(cls) -> bool:
        """Check if change tracking is enabled for this pattern.

        Returns:
            True if change tracking is enabled (default), False otherwise
        """
        if not hasattr(cls, "Pattern"):
            return True  # Default to enabled

        pattern_config = cls.Pattern
        return getattr(pattern_config, "track_changes", True)

    @classmethod
    def _get_tracked_fields(cls) -> set[str]:
        """Get the set of fields that should be tracked for changes.

        Returns:
            Set of field names to track
        """
        if not hasattr(cls, "Pattern"):
            # Track all columns except system fields
            columns = set(cls.__table__.columns.keys())
            return columns - {"id", "created_at", "updated_at"}

        pattern_config = cls.Pattern
        track_fields = getattr(pattern_config, "track_changes_fields", ["*"])
        exclude_fields = getattr(
            pattern_config, "track_changes_exclude", ["updated_at"]
        )

        if "*" in track_fields:
            # Track all columns
            columns = set(cls.__table__.columns.keys())
        else:
            # Track only specified fields
            columns = set(track_fields)

        # Remove excluded fields
        columns = columns - set(exclude_fields)

        # Always exclude system fields
        return columns - {"id", "created_at"}

    @classmethod
    def _setup_change_tracking(cls) -> None:
        """Set up SQLAlchemy event listeners for change tracking."""

        # Listen for updates to detect changes
        @event.listens_for(cls, "before_update")
        def detect_changes(mapper: Any, connection: Any, target: Any) -> None:
            """Detect field changes before update."""
            state = inspect(target)
            tracked_fields = cls._get_tracked_fields()
            changes = {}

            for attr in state.attrs:
                if attr.key not in tracked_fields:
                    continue

                hist = attr.history
                if hist.has_changes():
                    # Get old and new values
                    old_value = hist.deleted[0] if hist.deleted else None
                    new_value = hist.added[0] if hist.added else None

                    # Skip if values are the same (can happen with certain types)
                    if old_value == new_value:
                        continue

                    # Serialize values for storage
                    changes[attr.key] = {
                        "old": cls._serialize_value(old_value),
                        "new": cls._serialize_value(new_value),
                    }

            # Store changes for after_update event
            if changes:
                target._pending_changes = changes

        # Listen for successful updates to emit events
        @event.listens_for(cls, "after_update")
        def emit_change_events(mapper: Any, connection: Any, target: Any) -> None:
            """Emit change events after successful update."""
            if not hasattr(target, "_pending_changes"):
                return

            # Import here to avoid circular dependency
            from pattern_stack.atoms.patterns.context import get_current_user_id

            event_store = get_event_store()
            user_id = get_current_user_id()

            for field_name, change in target._pending_changes.items():
                event_data = EventData(
                    event_category=EventCategory.CHANGE,
                    event_type=f"{cls.__name__.lower()}.{field_name}_changed",
                    entity_type=cls.__name__,
                    entity_id=target.id,
                    field_name=field_name,
                    old_value=change["old"],
                    new_value=change["new"],
                    user_id=user_id,
                    timestamp=datetime.now(UTC),
                    expires_at=cls._calculate_event_expiry(),
                )

                # Store event (handle async operation in sync context)
                cls._emit_event_sync(event_store, event_data)

            # Clean up
            del target._pending_changes

        # Listen for inserts to track creation
        @event.listens_for(cls, "after_insert")
        def track_creation(mapper: Any, connection: Any, target: Any) -> None:
            """Track entity creation."""
            if not cls._should_track_changes():
                return

            from pattern_stack.atoms.patterns.context import get_current_user_id

            # Get initial field values
            initial_values = {}
            for column in cls.__table__.columns:
                if column.key not in ["id", "created_at", "updated_at"]:
                    value = getattr(target, column.key, None)
                    if value is not None:
                        initial_values[column.key] = cls._serialize_value(value)

            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"{cls.__name__.lower()}.created",
                entity_type=cls.__name__,
                entity_id=target.id,
                metadata={"fields": initial_values},
                user_id=get_current_user_id(),
                timestamp=datetime.now(UTC),
                expires_at=cls._calculate_event_expiry(),
            )

            # Store the event (handle async operation in sync context)
            event_store = get_event_store()
            cls._emit_event_sync(event_store, event_data)

        # Listen for deletes to track deletion
        @event.listens_for(cls, "after_delete")
        def track_deletion(mapper: Any, connection: Any, target: Any) -> None:
            """Track entity deletion."""
            if not cls._should_track_changes():
                return

            from pattern_stack.atoms.patterns.context import get_current_user_id

            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"{cls.__name__.lower()}.deleted",
                entity_type=cls.__name__,
                entity_id=target.id,
                metadata={"soft_delete": hasattr(target, "deleted_at")},
                user_id=get_current_user_id(),
                timestamp=datetime.now(UTC),
                expires_at=cls._calculate_event_expiry(),
            )

            # Store the event (handle async operation in sync context)
            event_store = get_event_store()
            cls._emit_event_sync(event_store, event_data)

    @staticmethod
    def _serialize_value(value: Any) -> Any:
        """Convert values to JSON-serializable format.

        Args:
            value: Value to serialize

        Returns:
            JSON-serializable representation of the value
        """
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, UUID):
            return str(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if isinstance(value, Decimal):
            return float(value)
        if hasattr(value, "dict"):  # Pydantic models
            return value.dict()
        if hasattr(value, "__dict__"):  # Other objects
            return {k: v for k, v in value.__dict__.items() if not k.startswith("_")}
        # Try JSON encoding, fall back to string
        try:
            json.dumps(value)
            return value
        except (TypeError, ValueError):
            return str(value)

    @classmethod
    def _calculate_event_expiry(cls) -> datetime | None:
        """Calculate when events should expire based on retention policy.

        Returns:
            Expiry datetime or None for no expiry
        """
        if not hasattr(cls, "Pattern"):
            return None

        pattern_config = cls.Pattern
        retention = getattr(pattern_config, "change_retention", "365d")

        if not retention or retention == "forever":
            return None

        # Parse retention string (e.g., "365d", "90d", "2y")
        import re

        match = re.match(r"(\d+)([dmy])", retention.lower())
        if not match:
            logger.warning(f"Invalid retention format: {retention}, using no expiry")
            return None

        amount = int(match.group(1))
        unit = match.group(2)

        from datetime import timedelta

        now = datetime.now(UTC)

        if unit == "d":
            return now + timedelta(days=amount)
        if unit == "m":
            return now + timedelta(days=amount * 30)  # Approximate
        if unit == "y":
            return now + timedelta(days=amount * 365)  # Approximate

        return None

    @classmethod
    def _emit_event_sync(cls, event_store: Any, event_data: EventData) -> None:
        """Emit an event from a synchronous context (SQLAlchemy event listener).

        This method handles the complexity of calling async code from sync context,
        which is necessary because SQLAlchemy event listeners are synchronous.

        Args:
            event_store: The event store instance
            event_data: The event data to emit
        """
        import asyncio

        try:
            # Try to get the running event loop
            loop = asyncio.get_running_loop()

            # We're in an async context but called from sync code
            # Create a task and let it run asynchronously
            task = asyncio.create_task(event_store.emit(event_data))

            # Store task reference to prevent garbage collection
            # This is important for fire-and-forget operations
            if not hasattr(cls, "_event_tasks"):
                cls._event_tasks = []
            cls._event_tasks.append(task)  # type: ignore[attr-defined]

            # Clean up completed tasks periodically
            if len(cls._event_tasks) > 100:  # type: ignore[attr-defined]
                cls._event_tasks = [t for t in cls._event_tasks if not t.done()]  # type: ignore[attr-defined]

        except RuntimeError:
            # No running loop in this thread
            # For test environments, we'll create a temporary event loop
            # Note: This is less ideal but necessary for sync SQLAlchemy events

            # Check if we're in a thread with an event loop policy
            try:
                # Create a new event loop for this operation
                loop = asyncio.new_event_loop()
                try:
                    # Run the async operation to completion
                    loop.run_until_complete(event_store.emit(event_data))
                finally:
                    # Clean up the loop
                    loop.close()
            except Exception as e:
                # Log the error but don't fail the database operation
                logger.warning(f"Failed to emit event: {e}")
                # Store for later processing if needed
                if not hasattr(cls, "_pending_events"):
                    cls._pending_events = []
                cls._pending_events.append(event_data)  # type: ignore[attr-defined]

    # ============================================================================
    # Query Methods for Change Tracking
    # ============================================================================

    async def get_changes(
        self,
        fields: list[str] | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
    ) -> list[Any]:
        """Get change history for this entity.

        Args:
            fields: Specific fields to filter by
            since: Only get changes after this time
            until: Only get changes before this time
            limit: Maximum number of results

        Returns:
            List of change events
        """
        event_store = get_event_store()

        filters = EventFilters(
            event_category=EventCategory.CHANGE,
            entity_type=self.__class__.__name__,
            entity_id=self.id,
            timestamp_from=since,
            timestamp_to=until,
            limit=limit,
        )

        events = await event_store.query(filters)

        # Filter by fields if specified
        if fields:
            events = [e for e in events if e.field_name in fields]

        return events

    async def get_field_history(
        self, field_name: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        """Get historical values for a specific field.

        Args:
            field_name: Name of the field
            limit: Maximum number of results

        Returns:
            List of field changes with timestamps
        """
        changes = await self.get_changes(fields=[field_name], limit=limit)

        return [
            {
                "timestamp": event.timestamp,
                "old_value": event.old_value,
                "new_value": event.new_value,
                "changed_by": event.user_id,
            }
            for event in changes
        ]

    async def get_last_modified_fields(self) -> dict[str, datetime]:
        """Get last modification time for each field.

        Returns:
            Dictionary mapping field names to last modified timestamps
        """
        changes = await self.get_changes(limit=1000)  # Get recent changes

        last_modified = {}
        for change_event in changes:
            if change_event.field_name and change_event.field_name not in last_modified:
                last_modified[change_event.field_name] = change_event.timestamp

        return last_modified
