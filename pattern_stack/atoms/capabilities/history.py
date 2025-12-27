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
    """Capability for tracking entity history including changes and state transitions.

    This capability configures how an entity tracks its history, combining:
    - Field-level change tracking (old/new values)
    - State machine transition events

    The capability applies configuration to the model's Pattern class that
    BasePattern already knows how to read for change tracking behavior.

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
        >>> # Basic usage - track all changes
        >>> class Order(EventPattern):
        ...     __tablename__ = "orders"
        ...     __capabilities__ = [HistoryCapability()]
        >>>
        >>> # Track only specific fields
        >>> class Product(CatalogPattern):
        ...     __tablename__ = "products"
        ...     __capabilities__ = [
        ...         HistoryCapability(
        ...             fields=["price", "stock_quantity"],
        ...             retention="365d"
        ...         )
        ...     ]
        >>>
        >>> # Track state transitions only
        >>> class Ticket(EventPattern):
        ...     __tablename__ = "tickets"
        ...     __capabilities__ = [
        ...         HistoryCapability(
        ...             track_changes=False,
        ...             track_state=True
        ...         )
        ...     ]
    """

    track_changes: bool = True
    track_state: bool = True
    fields: Sequence[str] = field(default_factory=lambda: ["*"])
    exclude: Sequence[str] = field(default_factory=lambda: ["updated_at"])
    retention: str | None = None
    expose_api: bool = True

    def apply(self, model: Any) -> None:
        """Apply this capability's configuration to the model.

        Sets attributes on model.Pattern that BasePattern reads for
        change tracking and event emission behavior.

        Args:
            model: The model class to configure
        """
        # Ensure Pattern class exists
        if not hasattr(model, "Pattern"):
            model.Pattern = type("Pattern", (), {})

        pattern_config: Any = model.Pattern

        # Configure change tracking
        pattern_config.track_changes = self.track_changes
        pattern_config.track_changes_fields = list(self.fields)
        pattern_config.track_changes_exclude = list(self.exclude)

        # Configure state transition tracking
        pattern_config.emit_state_transitions = self.track_state

        # Configure retention (used by event cleanup)
        if self.retention is not None:
            pattern_config.change_retention = self.retention
            pattern_config.event_retention = self.retention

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
            >>> capability = HistoryCapability()
            >>> capability.apply(Order)
            >>> router = capability.get_router(Order)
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
