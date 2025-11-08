from datetime import datetime
from typing import Any

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin

class InvalidStateTransitionError(Exception):
    current_state: str
    target_state: str
    allowed: list[str]

    def __init__(
        self,
        current_state: str,
        target_state: str,
        allowed: list[str],
        message: str | None = None,
    ) -> None: ...

class StateTransitionHookError(Exception):
    hook_name: str
    original_error: Exception

    def __init__(self, hook_name: str, original_error: Exception) -> None: ...

class EventPattern(ReferenceNumberMixin, BasePattern):
    __abstract__: bool

    class Pattern:
        entity: str
        reference_prefix: str
        states: dict[str, list[str]]
        initial_state: str
        event_retention: str
        emit_state_transitions: bool

    # State machine fields
    state: str
    deleted_at: datetime | None

    def __init__(self, **kwargs: Any) -> None: ...
    def transition_to(self, new_state: str) -> None: ...
    def can_transition_to(self, state: str) -> bool: ...
    def get_allowed_transitions(self) -> list[str]: ...
    def soft_delete(self) -> None: ...
    def restore(self) -> None: ...
    @property
    def is_deleted(self) -> bool: ...
    def validate(self) -> None: ...
    async def emit_event(
        self,
        event_type: str,
        metadata: dict[str, Any] | None = None,
        persist: bool | None = None,
        broadcast: bool | None = None,
    ) -> None: ...
    async def get_events(
        self,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        event_categories: list[Any] | None = None,
    ) -> list[Any]: ...
    async def get_state_history(self) -> list[Any]: ...
    async def get_business_events(
        self, event_types: list[str] | None = None
    ) -> list[Any]: ...
    async def get_timeline(self) -> list[Any]: ...
