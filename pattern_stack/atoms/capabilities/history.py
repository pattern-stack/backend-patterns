"""HistoryCapability for combined change tracking and state transitions.

This module provides a capability that combines change tracking and state
transition event tracking, with optional /history API endpoint exposure.
"""

from collections.abc import AsyncGenerator, Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from fastapi import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

# Type alias for database dependency
DbDependency = Callable[..., AsyncGenerator[AsyncSession, None]]


@dataclass
class HistoryCapability:
    """Capability for tracking entity history and exposing history API.

    Implements the Capability protocol. Configuration is read lazily by
    BasePattern when needed - no runtime modification of model classes.

    Provides:
    - Change tracking configuration (which fields, retention)
    - State transition tracking configuration
    - GET /history endpoint for querying entity history

    Attributes:
        track_changes: Enable field-level change tracking
        track_state: Enable state transition event tracking
        fields: List of fields to track, or ["*"] for all fields
        exclude: List of fields to exclude from tracking
        retention: How long to retain history events. Valid formats:
            - "365d" (days), "2y" (years), "7y" (years)
            - "forever" or None for indefinite retention
        expose_api: Whether to expose a /history endpoint

    Example:
        >>> from pattern_stack.atoms.capabilities import HistoryCapability
        >>>
        >>> class Transaction(EventPattern):
        ...     class Pattern:
        ...         history = HistoryCapability(
        ...             track_changes=True,
        ...             track_state=True,
        ...             exclude=["updated_at"],
        ...             retention="7y",
        ...             expose_api=True,
        ...         )
    """

    track_changes: bool = True
    track_state: bool = True
    fields: Sequence[str] = field(default_factory=lambda: ["*"])
    exclude: Sequence[str] = field(default_factory=lambda: ["updated_at"])
    retention: str | None = None
    expose_api: bool = True

    def configure(self, model: type) -> dict[str, Any]:
        """Return configuration for BasePattern to use.

        This is called by BasePattern._get_capability_config() when it
        needs to determine tracking behavior.

        Args:
            model: The model class this capability is attached to

        Returns:
            Configuration dict with tracking settings
        """
        config: dict[str, Any] = {
            "track_changes": self.track_changes,
            "track_changes_fields": list(self.fields),
            "track_changes_exclude": list(self.exclude),
            "emit_state_transitions": self.track_state,
        }

        if self.retention is not None:
            config["change_retention"] = self.retention
            config["event_retention"] = self.retention

        return config

    def get_router(
        self,
        model: type,
        db_dependency: DbDependency | None = None,
    ) -> APIRouter | None:
        """Get the FastAPI router for history endpoints.

        Creates a router with GET /history endpoint for the entity if
        expose_api is True.

        Args:
            model: The model class this capability is attached to
            db_dependency: Optional custom database session dependency

        Returns:
            Configured FastAPI router, or None if expose_api is False

        Example:
            >>> class Order(EventPattern):
            ...     class Pattern:
            ...         history = HistoryCapability()
            >>>
            >>> router = Order.Pattern.history.get_router(Order)
            >>> if router:
            ...     app.include_router(router, prefix="/orders/{id}")
        """
        if not self.expose_api:
            return None

        # Import here to avoid circular imports
        from pattern_stack.atoms.capabilities.routers.history import (
            create_history_router,
        )

        return create_history_router(
            entity_type=model.__name__,
            capability=self,
            db_dependency=db_dependency,
        )

    def __repr__(self) -> str:
        """String representation of the capability."""
        parts = []
        if self.track_changes:
            parts.append("changes")
        if self.track_state:
            parts.append("state")

        tracking = "+".join(parts) if parts else "none"
        api = "api" if self.expose_api else "no-api"
        retention = str(self.retention) if self.retention else "forever"

        return f"HistoryCapability({tracking}, {api}, retention={retention})"
