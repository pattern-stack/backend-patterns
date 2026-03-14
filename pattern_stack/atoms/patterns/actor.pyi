from datetime import datetime
from typing import Any, ClassVar

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin

class ActorPattern(ReferenceNumberMixin, BasePattern):
    __abstract__: bool

    # Field length constants
    MAX_DISPLAY_NAME_LENGTH: ClassVar[int]
    MAX_ACTOR_TYPE_LENGTH: ClassVar[int]
    MAX_EMAIL_LENGTH: ClassVar[int]
    MAX_PHONE_LENGTH: ClassVar[int]
    MAX_EXTERNAL_ID_LENGTH: ClassVar[int]

    # Valid actor types
    VALID_ACTOR_TYPES: ClassVar[list[str]]
    CONTACTABLE_TYPES: ClassVar[list[str]]

    class Pattern:
        entity: str = ...
        reference_prefix: str = ...
        track_changes: bool = ...
        change_retention: str = ...
        track_changes_exclude: ClassVar[list[str]] = ...

    # Actor identification fields
    display_name: str
    actor_type: str

    # Contact fields
    email: str | None
    phone: str | None

    # Profile and metadata fields
    profile_data: dict[str, Any]
    integration_metadata: dict[str, Any]

    # System integration fields
    external_id: str | None

    # Activity tracking fields
    last_activity_at: datetime | None
    activity_count: int

    def __init__(self, **kwargs: Any) -> None: ...
    def _validate_email(self, email: str) -> None: ...
    def _validate_phone(self, phone: str) -> None: ...
    def validate(self) -> None: ...
    def record_activity(self) -> None: ...
    def get_activity_metrics(self) -> dict[str, Any]: ...
    def is_contactable(self) -> bool: ...
    def set_contact_info(
        self, email: str | None = None, phone: str | None = None
    ) -> None: ...
    def update_profile(self, updates: dict[str, Any]) -> None: ...
    def get_actor_summary(self) -> dict[str, Any]: ...
