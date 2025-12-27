"""Protocol definition for Pattern Stack capabilities."""

from collections.abc import Callable
from typing import Any, Protocol, runtime_checkable

from fastapi import APIRouter


@runtime_checkable
class Capability(Protocol):
    """Protocol that all Pattern Stack capabilities implement.

    Capabilities provide:
    1. Configuration that affects model behavior (tracking, validation, etc.)
    2. Optional API endpoints (routers)

    BasePattern discovers capabilities by scanning Pattern class attributes
    for objects implementing this protocol (duck typing via @runtime_checkable).

    Example:
        class HistoryCapability:
            def configure(self, model: type) -> dict[str, Any]:
                return {"track_changes": True}

            def get_router(self, model, db_dependency=None) -> APIRouter | None:
                return create_history_router(...)
    """

    def configure(self, model: type) -> dict[str, Any]:
        """Return configuration dict for this capability.

        Keys should match Pattern config attributes that BasePattern reads:
        - track_changes: bool
        - track_changes_fields: list[str]
        - track_changes_exclude: list[str]
        - emit_state_transitions: bool
        - change_retention: str | None
        - event_retention: str | None

        Only include keys this capability controls. BasePattern merges
        configuration from all capabilities, with later ones overriding.

        Args:
            model: The model class this capability is attached to

        Returns:
            Dict of config key -> value
        """
        ...

    def get_router(
        self,
        model: type,
        db_dependency: Callable[..., Any] | None = None,
    ) -> APIRouter | None:
        """Return FastAPI router for this capability's endpoints.

        Called during app setup to collect routers from all capabilities.

        Args:
            model: The model class this capability is attached to
            db_dependency: Optional database session dependency for endpoints

        Returns:
            APIRouter if this capability exposes API endpoints, None otherwise
        """
        ...
