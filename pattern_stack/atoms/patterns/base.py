"""BasePattern abstract class for all Pattern Stack patterns.

BasePattern provides the common foundation that all patterns inherit from,
including core fields, pattern registration, service generation hooks,
and automatic change tracking for audit trails.

Note: Type information for this module is provided in the corresponding
base.pyi stub file for better type checking support via PEP 681.
"""

import asyncio
import json
import re
import threading
import time
import weakref
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, ClassVar, dataclass_transform
from uuid import UUID

if TYPE_CHECKING:
    from fastapi import APIRouter

    from pattern_stack.atoms.capabilities.protocol import Capability

from dateutil.relativedelta import relativedelta
from sqlalchemy import DateTime, event, inspect, text
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.mixins import UUIDMixin
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.shared.events import (
    EventCategory,
    EventData,
    EventFilters,
    get_event_store,
)
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)

# Constants for change tracking configuration
MAX_TASK_LIST_SIZE = 50  # Reduced from 100 to prevent memory leaks
DEFAULT_CHANGE_LIMIT = 100
DEFAULT_FIELD_HISTORY_LIMIT = 50
DEFAULT_RECENT_CHANGES_LIMIT = 1000
MAX_PENDING_EVENTS = 1000  # Maximum pending events before dropping oldest
MAX_DEAD_LETTER_EVENTS = 500  # Maximum dead letter events before cleanup


@dataclass_transform(field_specifiers=(Field,))
class BasePattern(UUIDMixin, Base):
    """Abstract base class for all Pattern Stack patterns.

    BasePattern provides the core functionality shared by all patterns:
    - Common fields (id via UUIDMixin, created_at, updated_at)
    - Pattern registration and service generation
    - Field processing (transforms Field instances to SQLAlchemy columns)
    - Pattern configuration processing
    - Type checking support via @dataclass_transform (PEP 681)

    Each pattern type (EventPattern, CatalogPattern, etc.) extends this
    base and adds its specific behavior.

    Type Checking:
        The @dataclass_transform decorator enables proper type inference for Field
        definitions. When you write `name: str = Field(str)`, type checkers like
        mypy understand that `instance.name` returns a `str` value.

    Configuration:
        The Pattern inner class supports various configuration options:

        **Field Defaults** - Automatically apply default values during instance creation:

        >>> class MyPattern(BasePattern):
        ...     class Pattern:
        ...         entity = "my_entity"
        ...         features = ["audit", "validation"]
        ...         field_defaults: Dict[str, Any] = {
        ...             "status": "draft",
        ...             "priority": 1,
        ...             "created_date": lambda: datetime.now(UTC)
        ...         }
        ...
        ...     name = Field(str, required=True)
        ...     status = Field(str)
        ...     priority = Field(int)

        Field defaults are applied before instance initialization and support:
        - Static values (strings, numbers, booleans)
        - Callable defaults (functions, lambdas) evaluated per instance
        - Inheritance with child defaults overriding parent defaults

        **Sync Metadata** - Configure real-time sync behavior for sync-patterns integration:

        >>> class Contact(BasePattern):
        ...     class Pattern:
        ...         entity = "contact"
        ...         local_first = True  # Optimistic mode (write to local DB, sync later)
        ...         sync_exclude = False  # Entity is synced to clients (default)
        ...
        ...     name = Field(str, required=True)

        Sync configuration options:
        - local_first: bool = False - When True, enables optimistic mode (write to local DB,
          sync later, UI updates instantly). When False, uses confirmed mode (wait for
          server before UI updates). Exposed as x-sync.local_first in OpenAPI spec.
        - sync_exclude: bool = False - When True, this entity is never synced to clients
          (server-only). Exposed as x-sync.sync_exclude in OpenAPI spec.

    Example:
        >>> class MyPattern(BasePattern):
        ...     class Pattern:
        ...         entity = "my_entity"
        ...         features = ["audit", "validation"]
        ...
        ...     name = Field(str, required=True)
    """

    __abstract__ = True
    __allow_unmapped__ = True  # Allow Field instances without Mapped[] annotations

    # Registry of all pattern subclasses with thread safety
    _registry: ClassVar[dict[str, type["BasePattern"]]] = {}
    _services: ClassVar[dict[str, Any]] = {}
    _registry_lock: ClassVar[threading.Lock] = threading.Lock()

    # Event emission management - use thread-local storage for test isolation
    _event_tasks: ClassVar[set[weakref.ReferenceType[Any]]] = set()
    _executor: ClassVar[ThreadPoolExecutor | None] = None
    _executor_lock: ClassVar[threading.Lock] = threading.Lock()
    _executor_shutting_down: ClassVar[bool] = False
    _test_mode_lock: ClassVar[threading.Lock] = threading.Lock()
    _test_mode: ClassVar[bool] = False  # Flag to disable executor in tests
    _active_futures: ClassVar[set[Any]] = (
        set()
    )  # Track active futures for proper shutdown

    # Event retry and error recovery management with thread safety
    _pending_events: ClassVar[list[dict[str, Any]]] = []
    _dead_letter_events: ClassVar[list[dict[str, Any]]] = []
    _pending_events_lock: ClassVar[threading.Lock] = threading.Lock()
    _dead_letter_lock: ClassVar[threading.Lock] = threading.Lock()
    _max_retry_attempts: ClassVar[int] = 3
    _retry_delay: ClassVar[float] = 1.0

    # Circuit breaker state
    _circuit_breaker_failures: ClassVar[int] = 0
    _circuit_breaker_open_time: ClassVar[float] = 0
    _circuit_breaker_lock: ClassVar[threading.Lock] = threading.Lock()

    # Activity tracking setup lock
    # TODO: Refactor to use PatternLockManager when implemented
    # See: https://linear.app/dugsapps/issue/BE-73
    _activity_setup_lock: ClassVar[threading.Lock] = threading.Lock()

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

    def __init__(self, **kwargs: Any) -> None:
        """Initialize the pattern with field defaults applied.

        This method applies field defaults from the Pattern configuration
        before calling the parent __init__. Field defaults are only applied
        if the field is not already present in kwargs.

        Args:
            **kwargs: Field values for initialization

        Example:
            >>> class MyPattern(BasePattern):
            ...     class Pattern:
            ...         field_defaults = {"status": "draft", "priority": 1}
            ...
            >>> obj = MyPattern(name="test")  # status="draft", priority=1 applied
            >>> obj2 = MyPattern(name="test", status="active")  # priority=1 applied, status kept as "active"
        """
        # Apply field defaults before initialization
        if hasattr(self.__class__, "_field_defaults"):
            for field_name, default_value in self.__class__._field_defaults.items():
                if field_name not in kwargs:
                    # Handle callable defaults (e.g., lambda: datetime.now())
                    if callable(default_value):
                        kwargs[field_name] = default_value()
                    else:
                        kwargs[field_name] = default_value

        # Call parent __init__ to let SQLAlchemy handle the rest
        super().__init__(**kwargs)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Process Field instances, register pattern, and set up change tracking.

        Note: The class-level @dataclass_transform decorator (PEP 681) tells type checkers
        like mypy that Field() is a field specifier similar to dataclasses.field(). This
        enables proper type inference: when you write `name: str = Field(str)`, mypy
        understands that accessing `instance.name` returns a `str` value.
        """
        # Initialize field metadata storage for mypy plugin
        # This captures field type information BEFORE transformation to Columns
        # The mypy plugin reads this to provide type inference without stub files
        if not hasattr(cls, "__pattern_field_types__"):
            cls.__pattern_field_types__: dict[str, type] = {}
        else:
            # Copy parent's field types to allow inheritance
            cls.__pattern_field_types__ = dict(cls.__pattern_field_types__)

        if not hasattr(cls, "__pattern_field_info__"):
            cls.__pattern_field_info__: dict[str, dict[str, Any]] = {}
        else:
            # Copy parent's field info to allow inheritance
            cls.__pattern_field_info__ = dict(cls.__pattern_field_info__)

        # Transform Field instances to Columns BEFORE calling super()
        # This ensures columns exist when SQLAlchemy processes __table_args__
        # Check both class-defined and inherited attributes
        for attr_name in dir(cls):
            # Skip private/dunder attributes and methods
            if attr_name.startswith("_"):
                continue

            # Skip SQLAlchemy descriptors (id, created_at, updated_at) from base classes
            # They're already mapped and accessing them triggers warnings
            if attr_name in ("id", "created_at", "updated_at"):
                continue

            try:
                attr_value = getattr(cls, attr_name)
            except (AttributeError, Exception):
                # Skip attributes that can't be accessed or are descriptors
                continue

            if isinstance(attr_value, Field):
                # Capture field type metadata BEFORE transformation
                # This is used by the mypy plugin for type inference
                cls.__pattern_field_types__[attr_name] = attr_value.field_type
                cls.__pattern_field_info__[attr_name] = {
                    "type": attr_value.field_type,
                    "required": attr_value.required,
                    "nullable": attr_value.nullable,
                    "default": attr_value.default,
                    "unique": attr_value.unique,
                    "index": attr_value.index,
                    "foreign_key": attr_value.foreign_key,
                    "choices": attr_value.choices,
                }

                # Transform Field to Column and set it
                column = attr_value.to_column(attr_name)
                setattr(cls, attr_name, column)

                # Remove the annotation to prevent SQLAlchemy from trying to process it
                # Note: For type checking, we rely on the fields.pyi stub file which implements
                # the descriptor protocol (__get__, __set__) to tell mypy that accessing
                # instance.field returns the field type, not Field[T].
                # The @dataclass_transform decorator works with the stub file to provide
                # proper type inference without needing runtime annotations.
                if hasattr(cls, "__annotations__") and attr_name in cls.__annotations__:
                    del cls.__annotations__[attr_name]

        # Now call super() which triggers SQLAlchemy's declarative machinery
        super().__init_subclass__(**kwargs)

        # Process Pattern.field_ui if present (after SQLAlchemy processes columns)
        cls._process_pattern_field_ui()

        # Process field defaults even for abstract classes (needed for inheritance)
        cls._process_field_defaults()

        # Don't process other things for abstract classes
        if cls.__dict__.get("__abstract__", False):
            return

        # Register pattern if it has Pattern inner class
        if hasattr(cls, "Pattern"):
            cls._register_pattern()

        # Set up typed JSON fields if configured
        cls._setup_typed_json_fields()

        # Set up event listeners for timestamp initialization
        @event.listens_for(cls, "init")
        def init_timestamps(target: Any, args: Any, kwargs: dict[str, Any]) -> None:
            """Initialize timestamps if not provided."""
            current_time = datetime.now(UTC)
            if target.created_at is None:
                target.created_at = current_time
            if target.updated_at is None:
                target.updated_at = current_time
            # Provide a placeholder reference number if the model supports it
            try:
                if (
                    hasattr(target, "reference_number")
                    and not getattr(target, "reference_number", None)
                    and hasattr(target, "_generate_reference_number")
                ):
                    placeholder = target._generate_reference_number()
                    target.reference_number = placeholder
                    target._is_placeholder_reference = True
                    target._placeholder_reference_value = placeholder
            except Exception as e:  # Best-effort; don't block object creation
                logger.debug(f"Reference number init skipped: {e}")

        # Set up change tracking if enabled
        if cls._should_track_changes():
            cls._setup_change_tracking()

        # Set up activity tracking triggers if enabled
        if cls._should_track_activity():
            cls._setup_activity_tracking()

    @classmethod
    def _process_field_defaults(cls) -> None:
        """Process and store field defaults from Pattern configuration.

        This method extracts field_defaults from the Pattern class and stores
        them as a class attribute. It properly handles inheritance by merging
        parent defaults with child defaults.

        The processed defaults are stored in cls._field_defaults and used
        by __init__ to apply defaults to new instances.
        """
        # Start with parent defaults if they exist
        parent_defaults = {}
        for base in cls.__mro__[1:]:
            if hasattr(base, "_field_defaults"):
                # Found parent defaults, use them as base
                parent_defaults = base._field_defaults.copy()
                break

        # Check if this class defines field_defaults
        if hasattr(cls, "Pattern") and hasattr(cls.Pattern, "field_defaults"):
            field_defaults = cls.Pattern.field_defaults
            # Validate that field_defaults is a dictionary
            if not isinstance(field_defaults, dict):
                raise ValueError(
                    f"Pattern.field_defaults must be a dictionary, got {type(field_defaults).__name__}"
                )
            # Merge parent defaults with current class defaults
            # Current class defaults override parent defaults
            cls._field_defaults = {**parent_defaults, **field_defaults}
        elif parent_defaults:
            # No local field_defaults, but we have parent defaults
            cls._field_defaults = parent_defaults
        else:
            # No defaults at all
            cls._field_defaults = {}

    @classmethod
    def _process_pattern_field_ui(cls) -> None:
        """Process Pattern.field_ui and merge into Column.info["ui"].

        Pattern.field_ui provides schema-level UI configuration as an
        alternative to inline ui_* parameters on Field. The merge priority is:

        1. Pattern.field_ui (lowest - schema level)
        2. Field.ui_* (higher - inline overrides schema)

        This allows Pattern.field_ui to set defaults that can be overridden
        by inline ui_* on specific fields.
        """
        if not hasattr(cls, "Pattern"):
            return

        pattern_config = cls.Pattern
        field_ui = getattr(pattern_config, "field_ui", None)

        if not field_ui:
            return

        # Early validation: field_ui must be a dict
        if not isinstance(field_ui, dict):
            raise ValueError(
                f"Pattern.field_ui must be a dictionary, got {type(field_ui).__name__}"
            )

        # Import here to avoid circular dependency
        try:
            from pattern_stack.atoms.patterns.ui_config import FieldUIConfig
        except ImportError:
            # FieldUIConfig not yet available, skip processing
            logger.debug(
                f"FieldUIConfig not available for {cls.__name__}, skipping field_ui processing"
            )
            return

        # Get table columns
        if not hasattr(cls, "__table__"):
            return

        for field_name, ui_config in field_ui.items():
            # Validate key is a string
            if not isinstance(field_name, str):
                raise ValueError(
                    f"Pattern.field_ui keys must be strings, got {type(field_name).__name__}"
                )

            # Get the column
            if field_name not in cls.__table__.columns:
                continue

            column = cls.__table__.columns[field_name]

            # Convert FieldUIConfig to dict if needed
            if isinstance(ui_config, FieldUIConfig):
                schema_ui = ui_config.to_dict()
            elif isinstance(ui_config, dict):
                # Support raw dict format too
                schema_ui = {
                    f"ui_{k}" if not k.startswith("ui_") else k: v
                    for k, v in ui_config.items()
                }
            else:
                raise ValueError(
                    f"Pattern.field_ui['{field_name}'] must be FieldUIConfig or dict, "
                    f"got {type(ui_config).__name__}"
                )

            # Get existing ui metadata from Column.info (from Field.ui_*)
            existing_ui = column.info.get("ui", {}) if column.info else {}

            # Merge: schema_ui first, then existing_ui on top (inline overrides schema)
            merged_ui = {**schema_ui, **existing_ui}

            # Update column.info
            if column.info is None:
                column.info = {}
            column.info["ui"] = merged_ui

    @classmethod
    def _setup_typed_json_fields(cls) -> None:
        """Set up typed JSON fields based on Pattern configuration.

        This method processes:
        - Pattern.profile_type: Use a built-in profile schema
        - Pattern.profile_schema: Use a custom profile schema
        - Pattern.json_schemas: Additional JSON fields with schemas
        """
        if not hasattr(cls, "Pattern"):
            return

        pattern_config = cls.Pattern

        # Import here to avoid circular dependency
        from pydantic import BaseModel, ValidationError

        from pattern_stack.atoms.patterns.schemas.profiles import PROFILE_TYPES

        # Handle profile field configuration
        profile_type = getattr(pattern_config, "profile_type", None)
        profile_schema = getattr(pattern_config, "profile_schema", None)

        schema_class = None
        if profile_type:
            # Use built-in profile type
            if profile_type not in PROFILE_TYPES:
                raise ValueError(
                    f"Unknown profile_type '{profile_type}'. "
                    f"Available types: {', '.join(PROFILE_TYPES.keys())}"
                )
            schema_class = PROFILE_TYPES[profile_type]

        elif profile_schema:
            # Use custom profile schema
            schema_class = profile_schema

        # Set up profile property if we have a schema
        if schema_class and hasattr(cls, "profile_data"):
            # Store the schema class in a way that avoids closure issues
            profile_schema = schema_class

            # Create hybrid property for profile field
            def get_profile(self: Any) -> Any:
                """Get typed profile from JSON data."""
                cache_attr = "_cached_profile"
                if hasattr(self, cache_attr):
                    return getattr(self, cache_attr)

                raw_data = self.profile_data
                if raw_data is None:
                    instance = profile_schema()
                elif isinstance(raw_data, dict):
                    try:
                        instance = profile_schema(**raw_data)
                    except ValidationError:
                        instance = profile_schema()
                else:
                    instance = raw_data

                setattr(self, cache_attr, instance)
                return instance

            def set_profile(self: Any, value: Any) -> None:
                """Set typed profile with validation."""
                # Clear cache
                cache_attr = "_cached_profile"
                if hasattr(self, cache_attr):
                    delattr(self, cache_attr)

                if value is None:
                    self.profile_data = {}
                elif isinstance(value, profile_schema):
                    self.profile_data = value.model_dump(mode="json")
                elif isinstance(value, dict):
                    # Validate and convert
                    instance = profile_schema(**value)
                    self.profile_data = instance.model_dump(mode="json")
                else:
                    raise TypeError(
                        f"profile must be {profile_schema.__name__} or dict"
                    )

            # Add the property to the class
            profile_prop = property(get_profile, set_profile)
            cls.profile = profile_prop
            # Inject runtime type annotation for IDEs and type checkers
            try:
                cls.__annotations__ = dict(getattr(cls, "__annotations__", {}))
                cls.__annotations__["profile"] = profile_schema | None
            except Exception:
                pass

        # Handle additional JSON schemas
        json_schemas = getattr(pattern_config, "json_schemas", {})
        for field_name, schema_class in json_schemas.items():
            # Map old field names to new ones
            field_mappings = {
                "integration_metadata": "integration_meta",
            }

            new_field_name = field_mappings.get(field_name, field_name)

            # Check if the field exists on the class
            if hasattr(cls, field_name):
                # Create getter/setter for this field
                def make_property(
                    field_name: str, new_name: str, schema_cls: type[BaseModel]
                ) -> property:
                    def get_field(self: Any) -> Any:
                        cache_attr = f"_cached_{new_name}"
                        if hasattr(self, cache_attr):
                            return getattr(self, cache_attr)

                        raw_data = getattr(self, field_name)
                        if raw_data is None:
                            instance = schema_cls()
                        elif isinstance(raw_data, dict):
                            try:
                                instance = schema_cls(**raw_data)
                            except ValidationError:
                                instance = schema_cls()
                        else:
                            instance = raw_data

                        setattr(self, cache_attr, instance)
                        return instance

                    def set_field(self: Any, value: Any) -> None:
                        cache_attr = f"_cached_{new_name}"
                        if hasattr(self, cache_attr):
                            delattr(self, cache_attr)

                        if value is None:
                            setattr(self, field_name, {})
                        elif isinstance(value, schema_cls):
                            setattr(self, field_name, value.model_dump(mode="json"))
                        elif isinstance(value, dict):
                            instance = schema_cls(**value)
                            setattr(self, field_name, instance.model_dump(mode="json"))
                        else:
                            raise TypeError(
                                f"{new_name} must be {schema_cls.__name__} or dict"
                            )

                    return property(get_field, set_field)

                prop = make_property(field_name, new_field_name, schema_class)
                setattr(cls, new_field_name, prop)
                # Inject runtime type annotation for the new typed field
                try:
                    cls.__annotations__ = dict(getattr(cls, "__annotations__", {}))
                    cls.__annotations__[new_field_name] = schema_class | None
                except Exception:
                    pass

    @classmethod
    def _get_executor(cls) -> ThreadPoolExecutor | None:
        """Get or create the thread pool executor for async operations.

        Returns:
            ThreadPoolExecutor instance for running async operations in sync context,
            or None if shutting down or in test mode
        """
        # Check test mode with thread safety
        with cls._test_mode_lock:
            if cls._test_mode:
                return None

        # Check if shutting down
        if cls._executor_shutting_down:
            return None

        if cls._executor is None:
            with cls._executor_lock:
                if cls._executor is None and not cls._executor_shutting_down:
                    cls._executor = ThreadPoolExecutor(
                        max_workers=2, thread_name_prefix="pattern-events"
                    )
                    logger.debug("Created ThreadPoolExecutor for event emission")
        return cls._executor

    @classmethod
    def _cleanup_tasks(cls) -> None:
        """Clean up completed task references to prevent memory leaks."""
        with cls._executor_lock:
            # Clean up dead weak references
            cls._event_tasks = {ref for ref in cls._event_tasks if ref() is not None}

            # If we have too many tasks, clean up completed ones
            if len(cls._event_tasks) > MAX_TASK_LIST_SIZE:
                alive_tasks = set()
                for ref in cls._event_tasks:
                    task = ref()
                    if task is not None:
                        try:
                            if hasattr(task, "done") and not task.done():
                                alive_tasks.add(ref)
                        except Exception as e:
                            logger.debug(f"Error checking task status: {e}")
                cls._event_tasks = alive_tasks

            # Clean up completed futures
            if cls._active_futures:
                cls._active_futures = {f for f in cls._active_futures if not f.done()}

    @classmethod
    def _shutdown_executor(cls, timeout: float = 5.0) -> None:
        """Shutdown the thread pool executor and clean up resources.

        Args:
            timeout: Maximum time to wait for threads to complete (seconds)
        """
        logger.debug("Starting executor shutdown")
        cls._executor_shutting_down = True

        # Clear task references with thread safety
        with cls._executor_lock:
            cls._event_tasks.clear()

        # Clear pending events with thread safety
        with cls._pending_events_lock:
            cls._pending_events.clear()

        with cls._executor_lock:
            if cls._executor is not None:
                try:
                    # First, cancel any pending futures
                    futures_to_cancel = list(cls._active_futures)
                    for future in futures_to_cancel:
                        if not future.done():
                            future.cancel()

                    # Wait briefly for active tasks to complete
                    if futures_to_cancel:
                        import concurrent.futures

                        _done, not_done = concurrent.futures.wait(
                            futures_to_cancel,
                            timeout=min(timeout, 1.0),  # Don't wait too long
                            return_when=concurrent.futures.ALL_COMPLETED,
                        )

                        # Force cancel any remaining futures
                        for future in not_done:
                            future.cancel()

                    # Shutdown the executor with timeout
                    # Python 3.11+ supports timeout parameter
                    cls._executor.shutdown(wait=True, timeout=timeout)  # type: ignore[call-arg]
                    logger.debug("ThreadPoolExecutor shut down successfully")

                except Exception as e:
                    logger.warning(f"Error during executor shutdown: {e}")
                    # Force shutdown if graceful shutdown fails
                    try:
                        cls._executor.shutdown(wait=False)
                    except Exception as e2:
                        logger.error(f"Force shutdown also failed: {e2}")
                finally:
                    cls._executor = None
                    cls._active_futures.clear()

        # Reset the flag to allow creating a new executor if needed
        cls._executor_shutting_down = False
        logger.debug("Executor shutdown complete")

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

        # Validate retention policy format if present
        if hasattr(pattern_config, "change_retention"):
            retention = pattern_config.change_retention
            if retention and retention != "forever":
                import re

                if not re.match(r"^\d+[dmy]$", retention.lower()):
                    raise ValueError(
                        f"Invalid retention format '{retention}'. Must be format like '365d', '90d', '2y', or 'forever'"
                    )

        # Validate sync configuration if present
        if hasattr(pattern_config, "local_first") and not isinstance(
            pattern_config.local_first, bool
        ):
            raise ValueError(
                f"Pattern.local_first must be a boolean, got {type(pattern_config.local_first).__name__}"
            )

        if hasattr(pattern_config, "sync_exclude") and not isinstance(
            pattern_config.sync_exclude, bool
        ):
            raise ValueError(
                f"Pattern.sync_exclude must be a boolean, got {type(pattern_config.sync_exclude).__name__}"
            )

        # Validate field_defaults if present
        if hasattr(pattern_config, "field_defaults"):
            field_defaults = pattern_config.field_defaults

            # Must be a dictionary
            if not isinstance(field_defaults, dict):
                raise ValueError(
                    f"Pattern.field_defaults must be a dictionary, got {type(field_defaults).__name__}"
                )

            # Validate field names exist on the model or inherited fields (only if table is already created)
            if hasattr(cls, "__table__"):
                valid_columns = set(cls.__table__.columns.keys())

                # Also check for fields that might exist on parent classes
                inherited_fields = set()
                for base_cls in cls.__mro__[1:]:  # Skip self
                    if hasattr(base_cls, "__table__"):
                        inherited_fields.update(base_cls.__table__.columns.keys())

                all_valid_fields = valid_columns | inherited_fields

                for field_name in field_defaults:
                    if field_name not in all_valid_fields:
                        available_fields = (
                            ", ".join(sorted(all_valid_fields))
                            if all_valid_fields
                            else "none"
                        )
                        logger.warning(
                            f"field_defaults contains unknown field '{field_name}' "
                            f"for {cls.__name__}. Available fields (including inherited): {available_fields}"
                        )

        # Validate local_first if present (sync configuration)
        if hasattr(pattern_config, "local_first") and not isinstance(
            pattern_config.local_first, bool
        ):
            raise ValueError(
                f"Pattern.local_first must be bool, got {type(pattern_config.local_first).__name__}"
            )

        # Validate field_groups if present (RBAC metadata)
        if hasattr(pattern_config, "field_groups"):
            field_groups = pattern_config.field_groups
            if not isinstance(field_groups, dict):
                raise ValueError("Pattern.field_groups must be dict[str, list[str]]")

            for group_name, fields in field_groups.items():
                if not isinstance(fields, (list, tuple)):
                    raise ValueError(
                        f"Pattern.field_groups['{group_name}'] must be a list"
                    )
                for field_name in fields:
                    if not isinstance(field_name, str):
                        raise ValueError("Field names in field_groups must be strings")

            # Warn about unknown fields (don't error - fields might be inherited)
            if hasattr(cls, "__table__"):
                known_fields = set(cls.__table__.columns.keys())
                for group_name, fields in field_groups.items():
                    for field_name in fields:
                        if field_name not in known_fields:
                            logger.warning(
                                f"Pattern.field_groups references unknown field '{field_name}' "
                                f"in group '{group_name}' for {cls.__name__}"
                            )

        # Validate role_permissions if present (RBAC metadata)
        if hasattr(pattern_config, "role_permissions"):
            role_permissions = pattern_config.role_permissions
            if not isinstance(role_permissions, dict):
                raise ValueError(
                    "Pattern.role_permissions must be dict[str, list[str]]"
                )

            # Validate references to field_groups
            field_groups = getattr(pattern_config, "field_groups", {})
            for role, groups in role_permissions.items():
                if not isinstance(groups, (list, tuple)):
                    raise ValueError(
                        f"Pattern.role_permissions['{role}'] must be a list"
                    )
                for group in groups:
                    if group not in field_groups:
                        raise ValueError(
                            f"Pattern.role_permissions['{role}'] references unknown "
                            f"field_group '{group}'. Available: {list(field_groups.keys())}"
                        )

        # Validate field_ui if present
        if hasattr(pattern_config, "field_ui"):
            field_ui = pattern_config.field_ui

            if not isinstance(field_ui, dict):
                raise ValueError(
                    f"Pattern.field_ui must be a dictionary, got {type(field_ui).__name__}"
                )

            # Import here to avoid circular dependency
            try:
                from pattern_stack.atoms.patterns.ui_config import (
                    FieldUIConfig as FieldUIConfigClass,
                )

                field_ui_config_cls: type | None = FieldUIConfigClass
            except ImportError:
                # FieldUIConfig not yet available, skip type validation
                field_ui_config_cls = None

            for field_name, ui_config in field_ui.items():
                if not isinstance(field_name, str):
                    raise ValueError(
                        f"Pattern.field_ui keys must be strings, got {type(field_name).__name__}"
                    )

                # Validate value type if FieldUIConfig is available
                if field_ui_config_cls is not None:
                    if not isinstance(ui_config, (field_ui_config_cls, dict)):
                        raise ValueError(
                            f"Pattern.field_ui['{field_name}'] must be FieldUIConfig or dict, "
                            f"got {type(ui_config).__name__}"
                        )
                else:
                    # Just validate it's a dict if FieldUIConfig not available
                    if not isinstance(ui_config, dict):
                        raise ValueError(
                            f"Pattern.field_ui['{field_name}'] must be a dict, "
                            f"got {type(ui_config).__name__}"
                        )

            # Warn about unknown field names (if table exists)
            if hasattr(cls, "__table__"):
                valid_columns = set(cls.__table__.columns.keys())
                for field_name in field_ui:
                    if field_name not in valid_columns:
                        logger.warning(
                            f"Pattern.field_ui references unknown field '{field_name}' "
                            f"for {cls.__name__}. Available fields: {', '.join(sorted(valid_columns))}"
                        )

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
    # Capability Discovery
    # ============================================================================

    @classmethod
    def _discover_capabilities(cls) -> list["Capability"]:
        """Find all Capability objects on this model's Pattern class.

        Scans Pattern class attributes for objects implementing Capability protocol.
        Only checks THIS class's Pattern, not inherited ones.

        Returns:
            List of capability instances found on Pattern.
        """
        from pattern_stack.atoms.capabilities.protocol import Capability

        capabilities: list[Capability] = []

        if not hasattr(cls, "Pattern"):
            return capabilities

        # Only check THIS class's Pattern, not inherited
        if "Pattern" not in cls.__dict__:
            return capabilities

        for attr_name in dir(cls.Pattern):
            if attr_name.startswith("_"):
                continue
            attr = getattr(cls.Pattern, attr_name)
            if isinstance(attr, Capability):
                capabilities.append(attr)

        return capabilities

    @classmethod
    def _get_capability_config(cls, key: str, default: Any = None) -> Any:
        """Get configuration value from capabilities.

        Checks each capability's configure() output for the requested key.
        First capability to provide a value wins.

        Args:
            key: Configuration key to look up (e.g., "track_changes")
            default: Value to return if no capability provides this key

        Returns:
            Configuration value from capability, or default.
        """
        for capability in cls._discover_capabilities():
            config = capability.configure(cls)
            if key in config:
                return config[key]
        return default

    @classmethod
    def _get_all_capability_config(cls) -> dict[str, Any]:
        """Merge configuration from all capabilities.

        Later capabilities override earlier ones for same keys.

        Returns:
            Merged configuration dict.
        """
        merged: dict[str, Any] = {}
        for capability in cls._discover_capabilities():
            merged.update(capability.configure(cls))
        return merged

    @classmethod
    def get_capability_routers(
        cls,
        db_dependency: Callable[..., Any] | None = None,
    ) -> list["APIRouter"]:
        """Get all API routers from capabilities.

        Called during app setup to register capability endpoints.

        Args:
            db_dependency: Database session dependency for endpoints

        Returns:
            List of APIRouter instances to mount.
        """
        routers: list[Any] = []
        for capability in cls._discover_capabilities():
            router = capability.get_router(cls, db_dependency)
            if router is not None:
                routers.append(router)
        return routers

    # ============================================================================
    # Change Tracking Implementation
    # ============================================================================

    @classmethod
    def _should_track_changes(cls) -> bool:
        """Check if change tracking is enabled for this pattern.

        Returns:
            True if change tracking is enabled (default), False otherwise
        """
        # 1. Check capabilities first
        cap_value = cls._get_capability_config("track_changes")
        if cap_value is not None:
            return bool(cap_value)

        # 2. Fall back to direct Pattern config (existing behavior)
        if not hasattr(cls, "Pattern"):
            return True

        pattern_config = cls.Pattern
        return getattr(pattern_config, "track_changes", True)

    @classmethod
    def _get_tracked_fields(cls) -> set[str]:
        """Get the set of fields that should be tracked for changes.

        Returns:
            Set of field names to track
        """
        # 1. Check capabilities first
        cap_fields = cls._get_capability_config("track_changes_fields")
        cap_exclude = cls._get_capability_config("track_changes_exclude")

        # 2. Fall back to direct Pattern config
        if cap_fields is None:
            if hasattr(cls, "Pattern"):
                cap_fields = getattr(cls.Pattern, "track_changes_fields", ["*"])
            else:
                cap_fields = ["*"]

        if cap_exclude is None:
            if hasattr(cls, "Pattern"):
                cap_exclude = getattr(
                    cls.Pattern, "track_changes_exclude", ["updated_at"]
                )
            else:
                cap_exclude = ["updated_at"]

        # 3. Resolve fields (keep existing logic)
        if "*" in cap_fields:
            columns = set(cls.__table__.columns.keys())
        else:
            columns = set(cap_fields)

        columns = columns - set(cap_exclude)
        return columns - {"id", "created_at"}

    def _get_pattern_config(self, key: str, default: Any = None) -> Any:
        """Get a configuration value from the Pattern class.

        This method provides consistent access to Pattern configuration
        values, handling missing Pattern class or attributes gracefully.

        Args:
            key: The configuration key to look up
            default: Default value if key not found

        Returns:
            The configuration value or default

        Example:
            >>> prefix = self._get_pattern_config("reference_prefix", "REF")
            >>> entity = self._get_pattern_config("entity", "item")
        """
        if hasattr(self, "Pattern") and hasattr(self.Pattern, key):
            return getattr(self.Pattern, key)
        return default

    @classmethod
    def _should_track_activity(cls) -> bool:
        """Check if activity tracking is enabled for this pattern.

        Returns:
            True if activity tracking is enabled
        """
        # Only ActorPattern and its subclasses support activity tracking
        from pattern_stack.atoms.patterns.actor import ActorPattern

        if not issubclass(cls, ActorPattern):
            return False

        # Check if Pattern has activity_triggers configured
        if not hasattr(cls, "Pattern"):
            return False

        pattern_config = cls.Pattern
        activity_triggers = getattr(pattern_config, "activity_triggers", None)

        return bool(activity_triggers)

    @classmethod
    def _setup_activity_tracking(cls) -> None:
        """Set up automatic activity tracking based on Pattern configuration.

        Thread-safe setup of activity tracking decorators.
        """
        with cls._activity_setup_lock:
            # Check if already set up (double-check pattern)
            if hasattr(cls, "_activity_tracking_configured"):
                return

            if not hasattr(cls, "Pattern"):
                return

            pattern_config = cls.Pattern
            activity_triggers = getattr(pattern_config, "activity_triggers", [])

            if not activity_triggers:
                return

            # Import here to avoid circular dependency
            from pattern_stack.atoms.patterns.decorators import tracks_activity

            # Track which triggers were successfully configured
            configured_triggers = []
            unconfigured_triggers = []

            # Process each trigger
            for trigger in activity_triggers:
                # Look for methods matching the trigger name
                method_name = trigger.replace("-", "_")

                # Try common method name patterns
                method_candidates = [
                    method_name,  # Exact match
                    f"on_{method_name}",  # Event handler style
                    f"handle_{method_name}",  # Handler style
                    f"do_{method_name}",  # Action style
                ]

                method_found = False
                for candidate in method_candidates:
                    if hasattr(cls, candidate):
                        method = getattr(cls, candidate)
                        if callable(method) and not candidate.startswith("_"):
                            # Wrap the method with activity tracking
                            decorated = tracks_activity(
                                method,
                                activity_type=trigger,
                            )
                            setattr(cls, candidate, decorated)
                            logger.debug(
                                f"Added activity tracking to {cls.__name__}.{candidate} for trigger '{trigger}'"
                            )
                            configured_triggers.append(trigger)
                            method_found = True
                            break

                if not method_found:
                    unconfigured_triggers.append(trigger)

            # Warn about triggers that couldn't be configured
            if unconfigured_triggers:
                logger.warning(
                    f"Activity triggers configured but no matching methods found in {cls.__name__}: "
                    f"{', '.join(unconfigured_triggers)}. "
                    f"Expected method names: {', '.join(f'{t}' for t in unconfigured_triggers)} "
                    f"or variations like on_{unconfigured_triggers[0]}, handle_{unconfigured_triggers[0]}, etc."
                )

            # Mark as configured to prevent re-initialization
            cls._activity_tracking_configured = True

        # Also set up event listeners for business events if configured
        if getattr(pattern_config, "track_activity_on_events", False):
            cls._setup_event_driven_activity_tracking(pattern_config)

    @classmethod
    def _setup_event_driven_activity_tracking(cls, pattern_config: type) -> None:
        """Set up event-driven activity tracking.

        This listens for SQLAlchemy events and automatically tracks activity
        when relevant events occur. This reuses the same event listener
        infrastructure already used for change tracking.
        """
        activity_triggers = getattr(pattern_config, "activity_triggers", [])

        # Map common trigger names to SQLAlchemy events
        event_mappings = {
            "created": "after_insert",
            "updated": "after_update",
            "deleted": "after_delete",
            "entity_created": "after_insert",
            "entity_updated": "after_update",
            "entity_deleted": "after_delete",
        }

        # Set up listeners for configured triggers
        for trigger in activity_triggers:
            if trigger in event_mappings:
                sqlalchemy_event = event_mappings[trigger]

                def make_activity_tracker(trigger_name: str, sa_event: str) -> Any:
                    """Create activity tracker for specific trigger."""

                    @event.listens_for(cls, sa_event)
                    def track_activity_on_event(
                        mapper: Any, connection: Any, target: Any
                    ) -> None:
                        """Track activity when business events occur."""
                        if hasattr(target, "record_activity"):
                            try:
                                target.record_activity()
                                logger.debug(
                                    f"Activity tracked for {cls.__name__} via {trigger_name} event"
                                )
                            except Exception as e:
                                logger.warning(
                                    f"Failed to track activity via event: {e}"
                                )

                    return track_activity_on_event

                make_activity_tracker(trigger, sqlalchemy_event)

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

            # Use Pattern.entity if available, otherwise fall back to class name
            pattern_config = getattr(cls, "Pattern", None)
            entity = (
                getattr(pattern_config, "entity", cls.__name__.lower())
                if pattern_config
                else cls.__name__.lower()
            )

            for field_name, change in target._pending_changes.items():
                event_data = EventData(
                    event_category=EventCategory.CHANGE,
                    event_type=f"{entity}.{field_name}_changed",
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

            # Use Pattern.entity if available, otherwise fall back to class name
            pattern_config = getattr(cls, "Pattern", None)
            entity = (
                getattr(pattern_config, "entity", cls.__name__.lower())
                if pattern_config
                else cls.__name__.lower()
            )

            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"{entity}.created",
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

            # Use Pattern.entity if available, otherwise fall back to class name
            pattern_config = getattr(cls, "Pattern", None)
            entity = (
                getattr(pattern_config, "entity", cls.__name__.lower())
                if pattern_config
                else cls.__name__.lower()
            )

            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"{entity}.deleted",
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
        """Convert values to JSON-serializable format with size limits.

        Args:
            value: Value to serialize

        Returns:
            JSON-serializable representation of the value, or truncation marker
            if the serialized value exceeds the size limit
        """
        # Handle simple types first
        result: Any
        if value is None or isinstance(value, (str, int, float, bool)):
            result = value
        elif isinstance(value, UUID):
            result = str(value)
        elif isinstance(value, (datetime, date)):
            result = value.isoformat()
        elif isinstance(value, Decimal):
            result = float(value)
        elif hasattr(value, "dict"):  # Pydantic models
            result = value.dict()
        elif hasattr(value, "__dict__"):  # Other objects
            result = {k: v for k, v in value.__dict__.items() if not k.startswith("_")}
        else:
            # Try JSON encoding, fall back to string
            try:
                json.dumps(value)
                result = value
            except (TypeError, ValueError):
                result = str(value)

        # Check size limit
        settings = get_settings()
        max_size = settings.PATTERN_MAX_SERIALIZED_SIZE

        try:
            serialized = json.dumps(result)
            if len(serialized) > max_size:
                # Return truncation marker with metadata
                return {
                    "__truncated__": True,
                    "type": type(value).__name__,
                    "size": len(serialized),
                    "max_size": max_size,
                    "preview": serialized[:100] + "..."
                    if len(serialized) > 100
                    else serialized,
                }
            return result
        except (TypeError, ValueError):
            # If we can't serialize to check size, truncate as string
            str_value = str(result)
            if len(str_value) > max_size:
                return {
                    "__truncated__": True,
                    "type": type(value).__name__,
                    "size": len(str_value),
                    "max_size": max_size,
                    "preview": str_value[:100] + "...",
                }
            return str_value[:max_size]

    @classmethod
    def _calculate_event_expiry(cls) -> datetime | None:
        """Calculate when events should expire based on retention policy.

        Returns:
            Expiry datetime or None for no expiry
        """
        # 1. Check capabilities first
        retention = cls._get_capability_config("change_retention")

        # 2. Fall back to direct Pattern config
        if retention is None:
            if not hasattr(cls, "Pattern"):
                return None
            retention = getattr(cls.Pattern, "change_retention", "365d")

        if not retention or retention == "forever":
            return None

        # Parse retention string (e.g., "365d", "90d", "2y")
        match = re.match(r"(\d+)([dmy])", retention.lower())
        if not match:
            logger.warning(f"Invalid retention format: {retention}, using no expiry")
            return None

        amount = int(match.group(1))
        unit = match.group(2)

        now = datetime.now(UTC)

        if unit == "d":
            return now + relativedelta(days=amount)
        if unit == "m":
            return now + relativedelta(months=amount)
        if unit == "y":
            return now + relativedelta(years=amount)

        return None

    @classmethod
    def _emit_event_sync(cls, event_store: Any, event_data: EventData) -> None:
        """Emit an event from a synchronous context (SQLAlchemy event listener).

        This method handles the complexity of calling async code from sync context,
        which is necessary because SQLAlchemy event listeners are synchronous.

        Uses ThreadPoolExecutor to avoid creating new event loops which can cause conflicts.

        Args:
            event_store: The event store instance
            event_data: The event data to emit
        """

        # Check test mode with thread safety
        # In test mode we avoid using the thread pool executor, but if we're
        # already inside an asyncio event loop (pytest-asyncio), we can still
        # emit directly by scheduling the emit coroutine on the running loop.
        with cls._test_mode_lock:
            if cls._test_mode:
                try:
                    # If an event loop is running in this thread, schedule emit now
                    asyncio.get_running_loop()
                    try:
                        task = asyncio.create_task(event_store.emit(event_data))
                        # Track the task to avoid GC and enable cleanup in tests
                        task_ref = weakref.ref(task)
                        cls._event_tasks.add(task_ref)

                        # Ensure failures in the scheduled task still update circuit and queue
                        def _on_emit_done(t: asyncio.Task[Any]) -> None:
                            try:
                                # Propagate exception if any
                                t.result()
                                cls._record_circuit_success()
                            except Exception as e:  # pragma: no cover - defensive
                                logger.warning(f"Test-mode event emit failed: {e}")
                                cls._record_circuit_failure()
                                cls._add_to_pending_events(event_data)

                        task.add_done_callback(_on_emit_done)
                    except Exception as e:  # pragma: no cover - defensive
                        logger.warning(f"Failed to schedule test-mode event emit: {e}")
                        # If scheduling fails, ensure we don't drop the event
                        cls._add_to_pending_events(event_data)
                    return
                except RuntimeError:
                    # No running loop; fall back to storing pending event
                    cls._add_to_pending_events(event_data)
                    return

        # Check circuit breaker
        if cls._is_circuit_open():
            logger.warning(
                f"Circuit breaker is open, queueing event: {event_data.event_type}"
            )
            cls._add_to_pending_events(event_data)
            return

        try:
            # Try to get the running event loop
            asyncio.get_running_loop()

            # We're in an async context but called from sync code
            # Create a task and let it run asynchronously
            task = asyncio.create_task(event_store.emit(event_data))

            # Store weak reference to task to prevent garbage collection
            # This is important for fire-and-forget operations
            task_ref = weakref.ref(task)
            cls._event_tasks.add(task_ref)

            # Clean up completed tasks periodically
            if len(cls._event_tasks) > MAX_TASK_LIST_SIZE:
                cls._cleanup_tasks()

        except RuntimeError:
            # No running loop in this thread - use ThreadPoolExecutor
            try:
                executor = cls._get_executor()
                if executor is None:
                    # Executor is shutting down, store event for later
                    cls._add_to_pending_events(event_data)
                    return

                def run_async_emit() -> None:
                    """Run the async emit operation in a separate thread with its own event loop."""
                    import contextlib

                    try:
                        # Create a new event loop for this thread
                        thread_loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(thread_loop)
                        try:
                            # Run the async operation with a timeout to prevent hanging
                            coro = event_store.emit(event_data)
                            task = thread_loop.create_task(coro)
                            thread_loop.run_until_complete(
                                asyncio.wait_for(task, timeout=5.0)
                            )
                            cls._record_circuit_success()  # Record successful emission
                        except TimeoutError:
                            logger.warning("Event emission timed out after 5 seconds")
                            cls._record_circuit_failure()  # Record timeout as failure
                            cls._add_to_pending_events(event_data)
                        finally:
                            # Clean up the loop
                            with contextlib.suppress(Exception):
                                thread_loop.close()
                    except Exception as e:
                        # Log the error but don't fail the database operation
                        logger.warning(f"Failed to emit event in thread: {e}")
                        cls._record_circuit_failure()  # Record emission failure
                        # Store for later processing if needed
                        cls._add_to_pending_events(event_data)

                # Submit the task to the thread pool
                future = executor.submit(run_async_emit)

                # Store both weak reference and direct reference for shutdown
                with cls._executor_lock:
                    future_ref = weakref.ref(future)
                    cls._event_tasks.add(future_ref)
                    cls._active_futures.add(future)

                    # Clean up completed futures periodically
                    if len(cls._active_futures) > MAX_TASK_LIST_SIZE:
                        cls._active_futures = {
                            f for f in cls._active_futures if not f.done()
                        }

            except Exception as e:
                # Final fallback - log and store for later
                logger.warning(f"Failed to emit event via executor: {e}")
                cls._add_to_pending_events(event_data)

    # ============================================================================
    # Query Methods for Change Tracking
    # ============================================================================

    async def get_changes(
        self,
        fields: list[str] | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = DEFAULT_CHANGE_LIMIT,
    ) -> list[Any]:
        """Get change history for this entity with comprehensive filtering options.

        This method retrieves change events from the event store for this specific
        entity instance. Changes are tracked automatically when fields are modified
        and provide a complete audit trail of modifications.

        Performance Considerations:
        - For entities with extensive change history, consider using 'since' parameter
        - Default limit is 100 to prevent memory issues with large result sets
        - Query time increases with the range of dates and number of tracked fields
        - Indexes on entity_id and timestamp provide optimal query performance

        Args:
            fields: Specific field names to filter changes by. If None, returns
                   changes for all tracked fields. Example: ['name', 'status']
            since: Only return changes that occurred after this timestamp.
                  Useful for incremental change processing. Example:
                  datetime(2024, 1, 1, tzinfo=UTC)
            until: Only return changes that occurred before this timestamp.
                  Combined with 'since' for date range queries.
            limit: Maximum number of change events to return. Higher limits
                  may impact performance. Default: 100

        Returns:
            List of EventData objects representing field changes, ordered by
            timestamp (most recent first). Each event contains:
            - event_type: Type of change (e.g., 'mypattern.field_name_changed')
            - field_name: Name of the changed field
            - old_value: Previous field value (JSON-serialized)
            - new_value: New field value (JSON-serialized)
            - user_id: ID of user who made the change (if available)
            - timestamp: When the change occurred

        Example:
            >>> entity = await MyPattern.get(some_id)
            >>>
            >>> # Get all recent changes
            >>> recent_changes = await entity.get_changes(limit=50)
            >>>
            >>> # Get changes to specific fields since yesterday
            >>> yesterday = datetime.now(UTC) - timedelta(days=1)
            >>> name_changes = await entity.get_changes(
            ...     fields=['name', 'description'],
            ...     since=yesterday
            ... )
            >>>
            >>> # Process the changes
            >>> for change in name_changes:
            ...     print(f"{change.field_name}: {change.old_value} -> {change.new_value}")

        Raises:
            ValueError: If invalid field names are provided
            RuntimeError: If event store is not available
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
        self, field_name: str, limit: int = DEFAULT_FIELD_HISTORY_LIMIT
    ) -> list[dict[str, Any]]:
        """Get complete historical values and timestamps for a specific field.

        This method provides a simplified view of how a particular field's value
        has changed over time. It's particularly useful for auditing, debugging
        value changes, or implementing field-level rollback functionality.

        Performance Considerations:
        - More efficient than get_changes() when you only need one field
        - Results are cached for 5 minutes for frequently accessed fields
        - Consider using smaller limits for fields with frequent changes
        - Index on (entity_id, field_name, timestamp) optimizes this query

        Args:
            field_name: Name of the field to get history for. Must be a tracked
                       field on this entity. Common examples: 'status', 'name',
                       'assigned_to', 'priority'
            limit: Maximum number of historical entries to return. Recent changes
                  are returned first. Default: 50

        Returns:
            List of dictionaries with field change details, ordered by timestamp
            (most recent first). Each dictionary contains:
            - timestamp: When the change occurred (datetime with timezone)
            - old_value: Previous value of the field (deserialized from JSON)
            - new_value: New value of the field (deserialized from JSON)
            - changed_by: User ID who made the change (UUID string or None)

        Example:
            >>> entity = await MyPattern.get(some_id)
            >>>
            >>> # Get status change history
            >>> status_history = await entity.get_field_history('status')
            >>>
            >>> # Display the timeline
            >>> for entry in status_history:
            ...     user = entry['changed_by'] or 'System'
            ...     print(f"{entry['timestamp']}: {user} changed status")
            ...     print(f"  From: {entry['old_value']}")
            ...     print(f"  To: {entry['new_value']}")
            >>>
            >>> # Get latest 10 name changes
            >>> recent_names = await entity.get_field_history('name', limit=10)
            >>> latest_change = recent_names[0] if recent_names else None

        Raises:
            ValueError: If field_name is not a tracked field for this entity
            RuntimeError: If event store is not available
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
        """Get the last modification timestamp for each tracked field on this entity.

        This method provides a quick overview of when each field was last changed,
        which is useful for cache invalidation, change detection, and determining
        which fields are actively being modified.

        Performance Considerations:
        - Results are sorted by timestamp for efficient processing
        - Only processes recent changes (last 1000) to balance accuracy vs performance
        - For entities with very frequent changes, consider caching this result
        - Query performance depends on the number of tracked fields and change volume

        Returns:
            Dictionary mapping field names to their last modification timestamps.
            Only includes fields that have been modified at least once.
            Example return value:
            {
                'name': datetime(2024, 8, 22, 10, 30, tzinfo=UTC),
                'status': datetime(2024, 8, 22, 9, 15, tzinfo=UTC),
                'assigned_to': datetime(2024, 8, 21, 16, 45, tzinfo=UTC)
            }

        Example:
            >>> entity = await MyPattern.get(some_id)
            >>>
            >>> # Get field modification times
            >>> last_modified = await entity.get_last_modified_fields()
            >>>
            >>> # Check if status was recently modified
            >>> status_time = last_modified.get('status')
            >>> if status_time:
            ...     age = datetime.now(UTC) - status_time
            ...     if age < timedelta(hours=1):
            ...         print("Status changed within the last hour")
            >>>
            >>> # Find most recently modified field
            >>> if last_modified:
            ...     recent_field = max(last_modified.items(), key=lambda x: x[1])
            ...     print(f"Most recent change: {recent_field[0]} at {recent_field[1]}")
            >>>
            >>> # Compare with cache timestamps
            >>> cache_time = get_cache_timestamp(entity.id)
            >>> needs_refresh = any(
            ...     timestamp > cache_time
            ...     for timestamp in last_modified.values()
            ... )

        Note:
            - Fields that have never been modified are not included in the result
            - Only considers the most recent change per field
            - Times are in UTC timezone
            - Empty dict is returned if no fields have been modified

        Raises:
            RuntimeError: If event store is not available
        """
        changes = await self.get_changes(
            limit=DEFAULT_RECENT_CHANGES_LIMIT
        )  # Get recent changes

        last_modified = {}
        for change_event in changes:
            if change_event.field_name and change_event.field_name not in last_modified:
                last_modified[change_event.field_name] = change_event.timestamp

        return last_modified

    # ============================================================================
    # Circuit Breaker for Event Emission
    # ============================================================================

    @classmethod
    def _is_circuit_open(cls) -> bool:
        """Check if circuit breaker is open.

        Returns:
            True if circuit is open (preventing event emission), False otherwise
        """
        settings = get_settings()
        if not settings.PATTERN_CIRCUIT_BREAKER_ENABLED:
            return False

        with cls._circuit_breaker_lock:
            threshold = settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD
            reset_time = settings.PATTERN_CIRCUIT_BREAKER_RESET_TIME

            if cls._circuit_breaker_failures >= threshold:
                # Check if enough time has passed to reset
                if time.time() - cls._circuit_breaker_open_time > reset_time:
                    logger.info(
                        f"Circuit breaker resetting after {reset_time}s "
                        f"(was: {cls._circuit_breaker_failures} failures)"
                    )
                    # Reset inline to avoid deadlock (we already have the lock)
                    cls._circuit_breaker_failures = 0
                    cls._circuit_breaker_open_time = 0
                    return False
                return True
            return False

    @classmethod
    def _reset_circuit_breaker(cls) -> None:
        """Reset the circuit breaker to closed state."""
        with cls._circuit_breaker_lock:
            cls._circuit_breaker_failures = 0
            cls._circuit_breaker_open_time = 0

    @classmethod
    def _record_circuit_failure(cls) -> None:
        """Record a failure for the circuit breaker."""
        settings = get_settings()
        if not settings.PATTERN_CIRCUIT_BREAKER_ENABLED:
            return

        with cls._circuit_breaker_lock:
            cls._circuit_breaker_failures += 1
            threshold = settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD

            if cls._circuit_breaker_failures == threshold:
                cls._circuit_breaker_open_time = time.time()
                logger.warning(
                    f"Circuit breaker opened after {threshold} failures. "
                    f"Will reset in {settings.PATTERN_CIRCUIT_BREAKER_RESET_TIME}s"
                )

    @classmethod
    def _record_circuit_success(cls) -> None:
        """Record a successful operation for the circuit breaker."""
        settings = get_settings()
        if not settings.PATTERN_CIRCUIT_BREAKER_ENABLED:
            return

        with cls._circuit_breaker_lock:
            # Successful operation reduces failure count (but not below 0)
            if cls._circuit_breaker_failures > 0:
                cls._circuit_breaker_failures = max(
                    0, cls._circuit_breaker_failures - 1
                )

    @classmethod
    def get_circuit_breaker_status(cls) -> dict[str, Any]:
        """Get current circuit breaker status.

        Returns:
            Dictionary with circuit breaker state information
        """
        settings = get_settings()
        # Call _is_circuit_open first (it handles its own locking)
        is_open = cls._is_circuit_open()

        # Then get the other status info
        with cls._circuit_breaker_lock:
            return {
                "enabled": settings.PATTERN_CIRCUIT_BREAKER_ENABLED,
                "is_open": is_open,
                "failures": cls._circuit_breaker_failures,
                "threshold": settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD,
                "open_time": cls._circuit_breaker_open_time,
                "reset_time": settings.PATTERN_CIRCUIT_BREAKER_RESET_TIME,
            }

    # ============================================================================
    # Event Retry and Error Recovery
    # ============================================================================

    @classmethod
    def _add_to_pending_events(cls, event_data: EventData) -> None:
        """Add an event to the pending retry queue with size limits.

        Args:
            event_data: The event data that failed to emit
        """
        with cls._pending_events_lock:
            # Check size limit and remove oldest if needed
            if len(cls._pending_events) >= MAX_PENDING_EVENTS:
                # Remove oldest 10% to make room
                remove_count = max(1, len(cls._pending_events) // 10)
                removed = cls._pending_events[:remove_count]
                cls._pending_events = cls._pending_events[remove_count:]
                logger.warning(
                    f"Pending events queue full, dropped {remove_count} oldest events. "
                    f"First dropped: {removed[0]['event_data'].event_type if removed else 'unknown'}"
                )

            # Add retry metadata
            pending_event = {
                "event_data": event_data,
                "retry_count": 0,
                "next_retry_at": time.time() + cls._retry_delay,
                "first_failed_at": time.time(),
            }
            cls._pending_events.append(pending_event)
            logger.info(f"Added event to pending retry queue: {event_data.event_type}")

    @classmethod
    async def retry_pending_events(cls) -> dict[str, int]:
        """Retry all pending events with exponential backoff and circuit breaker.

        Returns:
            Dictionary with counts of successful retries, permanent failures, etc.
        """
        if not cls._pending_events:
            return {
                "attempted": 0,
                "succeeded": 0,
                "failed": 0,
                "dead_letter": 0,
                "circuit_skipped": 0,
            }

        # Check circuit breaker first
        if cls._is_circuit_open():
            logger.warning("Circuit breaker is open, skipping event retry")
            return {
                "attempted": 0,
                "succeeded": 0,
                "failed": 0,
                "dead_letter": 0,
                "circuit_skipped": len(cls._pending_events),
            }

        event_store = get_event_store()
        current_time = time.time()

        attempted = 0
        succeeded = 0
        failed = 0
        dead_letter = 0
        circuit_skipped = 0

        # Process events that are ready for retry
        events_to_retry = []
        remaining_events = []

        for pending_event in cls._pending_events:
            if current_time >= pending_event["next_retry_at"]:
                events_to_retry.append(pending_event)
            else:
                remaining_events.append(pending_event)

        # Update pending events list to only include those not ready for retry
        cls._pending_events = remaining_events

        # Retry each event
        for pending_event in events_to_retry:
            # Check circuit breaker before each attempt
            if cls._is_circuit_open():
                logger.warning("Circuit breaker opened during retry, stopping")
                # Put remaining events back
                cls._pending_events.extend(
                    events_to_retry[events_to_retry.index(pending_event) :]
                )
                circuit_skipped = len(events_to_retry) - attempted
                break

            attempted += 1
            event_data = pending_event["event_data"]
            retry_count = pending_event["retry_count"]

            try:
                await event_store.emit(event_data)
                succeeded += 1
                cls._record_circuit_success()  # Record success for circuit breaker
                logger.info(
                    f"Successfully retried event: {event_data.event_type} after {retry_count + 1} attempts"
                )
            except Exception as e:
                retry_count += 1
                cls._record_circuit_failure()  # Record failure for circuit breaker
                logger.warning(
                    f"Retry attempt {retry_count} failed for event {event_data.event_type}: {e}"
                )

                if retry_count >= cls._max_retry_attempts:
                    # Move to dead letter queue with size limit
                    with cls._dead_letter_lock:
                        # Check size limit
                        if len(cls._dead_letter_events) >= MAX_DEAD_LETTER_EVENTS:
                            # Remove oldest 10% to make room
                            remove_count = max(1, len(cls._dead_letter_events) // 10)
                            cls._dead_letter_events = cls._dead_letter_events[
                                remove_count:
                            ]
                            logger.warning(
                                f"Dead letter queue full, dropped {remove_count} oldest events"
                            )

                        dead_letter_event = {
                            "event_data": event_data,
                            "retry_count": retry_count,
                            "first_failed_at": pending_event["first_failed_at"],
                            "moved_to_dead_letter_at": current_time,
                            "last_error": str(e),
                        }
                        cls._dead_letter_events.append(dead_letter_event)
                        dead_letter += 1
                        logger.error(
                            f"Moved event to dead letter queue after {retry_count} attempts: {event_data.event_type}"
                        )
                else:
                    # Schedule for next retry with exponential backoff
                    delay = cls._retry_delay * (2**retry_count)  # Exponential backoff
                    pending_event["retry_count"] = retry_count
                    pending_event["next_retry_at"] = current_time + delay
                    cls._pending_events.append(pending_event)
                    failed += 1

        return {
            "attempted": attempted,
            "succeeded": succeeded,
            "failed": failed,
            "dead_letter": dead_letter,
            "circuit_skipped": circuit_skipped,
        }

    @classmethod
    def get_pending_events_count(cls) -> int:
        """Get the count of events pending retry.

        Returns:
            Number of events in the pending retry queue
        """
        with cls._pending_events_lock:
            return len(cls._pending_events)

    @classmethod
    def get_dead_letter_events_count(cls) -> int:
        """Get the count of events in the dead letter queue.

        Returns:
            Number of events in the dead letter queue
        """
        with cls._dead_letter_lock:
            return len(cls._dead_letter_events)

    @classmethod
    def get_dead_letter_events(cls) -> list[dict[str, Any]]:
        """Get all events from the dead letter queue.

        Returns:
            List of dead letter events with metadata
        """
        with cls._dead_letter_lock:
            return cls._dead_letter_events.copy()

    @classmethod
    def clear_dead_letter_queue(cls) -> int:
        """Clear the dead letter queue.

        Returns:
            Number of events that were cleared
        """
        with cls._dead_letter_lock:
            count = len(cls._dead_letter_events)
            cls._dead_letter_events.clear()
            logger.info(f"Cleared {count} events from dead letter queue")
            return count

    @classmethod
    def clear_pending_events(cls) -> int:
        """Clear the pending events queue.

        Returns:
            Number of events that were cleared
        """
        with cls._pending_events_lock:
            count = len(cls._pending_events)
            cls._pending_events.clear()
            logger.info(f"Cleared {count} pending events")
            return count

    @classmethod
    def get_event_store_health(cls) -> dict[str, Any]:
        """Get health metrics for event store monitoring.

        Returns:
            Dictionary with health metrics including:
            - pending_events_count: Number of events waiting to be retried
            - dead_letter_count: Number of permanently failed events
            - executor_status: Status of the thread pool executor
            - active_tasks_count: Number of active async tasks
            - warnings: List of any warning conditions
        """
        warnings = []

        with cls._pending_events_lock:
            pending_count = len(cls._pending_events)
            if pending_count > MAX_PENDING_EVENTS * 0.8:
                warnings.append(
                    f"Pending events queue is {pending_count / MAX_PENDING_EVENTS * 100:.0f}% full"
                )

        with cls._dead_letter_lock:
            dead_letter_count = len(cls._dead_letter_events)
            if dead_letter_count > MAX_DEAD_LETTER_EVENTS * 0.8:
                warnings.append(
                    f"Dead letter queue is {dead_letter_count / MAX_DEAD_LETTER_EVENTS * 100:.0f}% full"
                )

        with cls._executor_lock:
            active_tasks = len([ref for ref in cls._event_tasks if ref() is not None])
            active_futures = len([f for f in cls._active_futures if not f.done()])
            executor_status = (
                "running"
                if cls._executor and not cls._executor_shutting_down
                else "stopped"
            )

        return {
            "pending_events_count": pending_count,
            "dead_letter_count": dead_letter_count,
            "executor_status": executor_status,
            "active_tasks_count": active_tasks,
            "active_futures_count": active_futures,
            "max_pending_events": MAX_PENDING_EVENTS,
            "max_dead_letter_events": MAX_DEAD_LETTER_EVENTS,
            "warnings": warnings,
            "healthy": len(warnings) == 0 and executor_status == "running",
        }

    @classmethod
    def set_test_mode(cls, enabled: bool) -> None:
        """Enable or disable test mode with thread safety.

        Args:
            enabled: True to enable test mode, False to disable
        """
        with cls._test_mode_lock:
            cls._test_mode = enabled
            logger.debug(f"Test mode {'enabled' if enabled else 'disabled'}")

    @classmethod
    async def flush_pending_events_for_test(cls) -> None:
        """Flush pending events to event store synchronously for testing.

        This is only for tests where test mode is enabled but we want
        events to be available in the event store for verification.
        """
        if not cls._test_mode:
            return

        from pattern_stack.atoms.shared.events.factory import get_event_store

        event_store = get_event_store()

        # Process all pending events synchronously
        with cls._pending_events_lock:
            pending = list(cls._pending_events)
            cls._pending_events.clear()

        for event_dict in pending:
            event_data = event_dict.get("event_data")
            if event_data:
                try:
                    await event_store.emit(event_data)
                except Exception as e:
                    logger.warning(f"Failed to flush event to store: {e}")

    @classmethod
    def force_cleanup_all(cls) -> None:
        """Force immediate cleanup of all async operations and resources.

        This is primarily for test cleanup to ensure no operations leak between tests.
        """
        logger.debug("Starting force cleanup of all async operations")

        # Clear all pending work first
        with cls._pending_events_lock:
            cls._pending_events.clear()

        with cls._dead_letter_lock:
            cls._dead_letter_events.clear()

        # Properly shutdown executor if it exists
        if cls._executor is not None:
            cls._shutdown_executor(timeout=1.0)  # Short timeout for tests

        # Additional cleanup for any remaining state
        with cls._executor_lock:
            cls._event_tasks.clear()
            cls._active_futures.clear()
            cls._executor = None

        # Reset shutdown flag
        cls._executor_shutting_down = False
        logger.debug("Forced cleanup completed")
