import weakref
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Lock
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy.orm import Mapped

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.mixins import UUIDMixin
from pattern_stack.atoms.shared.events import EventData

class BasePattern(UUIDMixin, Base):
    __abstract__: bool
    __allow_unmapped__: bool

    # Field metadata for mypy plugin (populated during __init_subclass__)
    # Maps field names to their Python types for type inference
    __pattern_field_types__: ClassVar[dict[str, type]]
    # Maps field names to full field info (type, required, nullable, default, etc.)
    __pattern_field_info__: ClassVar[dict[str, dict[str, Any]]]

    # Registry of all pattern subclasses
    _registry: ClassVar[dict[str, type[BasePattern]]]
    _services: ClassVar[dict[str, Any]]
    _registry_lock: ClassVar[Lock]

    # Event emission infrastructure
    _event_tasks: ClassVar[set[weakref.ReferenceType[Any]]]
    _executor: ClassVar[ThreadPoolExecutor | None]
    _executor_lock: ClassVar[Lock]
    _executor_shutting_down: ClassVar[bool]
    _test_mode_lock: ClassVar[Lock]
    _test_mode: ClassVar[bool]
    _active_futures: ClassVar[set[Any]]

    # Event queues for reliability
    _pending_events: ClassVar[list[dict[str, Any]]]
    _dead_letter_events: ClassVar[list[dict[str, Any]]]
    _pending_events_lock: ClassVar[Lock]
    _dead_letter_lock: ClassVar[Lock]
    _max_retry_attempts: ClassVar[int]
    _retry_delay: ClassVar[float]

    # Circuit breaker state
    _circuit_breaker_failures: ClassVar[int]
    _circuit_breaker_open_time: ClassVar[float]
    _circuit_breaker_lock: ClassVar[Lock]

    # Activity tracking setup
    _activity_setup_lock: ClassVar[Lock]

    # Core timestamp fields
    id: Mapped[UUID]  # Inherited from UUIDMixin
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]

    # Field defaults from Pattern configuration
    _field_defaults: ClassVar[dict[str, Any]]

    class Pattern:
        entity: str
        features: list[str]
        field_defaults: dict[str, Any]
        track_changes: bool
        track_changes_fields: list[str]
        track_changes_exclude: list[str]
        change_retention: str
        profile_type: str | None
        profile_schema: type[Any] | None
        json_schemas: dict[str, type[Any]]

    def __init__(self, **kwargs: Any) -> None: ...
    @property
    def pattern_type(self) -> str: ...
    def validate(self) -> None: ...
    async def get_changes(
        self,
        fields: list[str] | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
    ) -> list[EventData]: ...
    async def get_field_history(
        self, field_name: str, limit: int = 50
    ) -> list[dict[str, Any]]: ...
    async def get_last_modified_fields(self) -> dict[str, datetime]: ...
    def _get_pattern_config(self, key: str, default: Any = None) -> Any: ...
    @classmethod
    def _register_pattern(cls) -> None: ...
    @classmethod
    def _validate_pattern_config(cls) -> None: ...
    @classmethod
    def _process_field_defaults(cls) -> None: ...
    @classmethod
    def _should_track_changes(cls) -> bool: ...
    @classmethod
    def _get_tracked_fields(cls) -> set[str]: ...
    @classmethod
    def _should_track_activity(cls) -> bool: ...
    @classmethod
    def _setup_change_tracking(cls) -> None: ...
    @classmethod
    def _setup_activity_tracking(cls) -> None: ...
    @classmethod
    def _setup_typed_json_fields(cls) -> None: ...
    @classmethod
    def _serialize_value(cls, value: Any) -> Any: ...
    @classmethod
    def _calculate_event_expiry(cls) -> datetime | None: ...
    @classmethod
    def _emit_event_sync(cls, event_store: Any, event_data: EventData) -> None: ...
    @classmethod
    async def retry_pending_events(cls) -> dict[str, int]: ...
    @classmethod
    def get_pending_events_count(cls) -> int: ...
    @classmethod
    def get_dead_letter_events_count(cls) -> int: ...
    @classmethod
    def get_dead_letter_events(cls) -> list[dict[str, Any]]: ...
    @classmethod
    def clear_dead_letter_queue(cls) -> int: ...
    @classmethod
    def clear_pending_events(cls) -> int: ...
    @classmethod
    def get_circuit_breaker_status(cls) -> dict[str, Any]: ...
    @classmethod
    def _is_circuit_open(cls) -> bool: ...
    @classmethod
    def _reset_circuit_breaker(cls) -> None: ...
    @classmethod
    def _record_circuit_failure(cls) -> None: ...
    @classmethod
    def _record_circuit_success(cls) -> None: ...
    @classmethod
    def get_event_store_health(cls) -> dict[str, Any]: ...
    @classmethod
    def set_test_mode(cls, enabled: bool) -> None: ...
    @classmethod
    async def flush_pending_events_for_test(cls) -> None: ...
    @classmethod
    def force_cleanup_all(cls) -> None: ...
    @classmethod
    def _shutdown_executor(cls, timeout: float = 5.0) -> None: ...
