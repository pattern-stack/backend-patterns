"""IntegrationCapability for declarative model-level integration configuration.

This module provides a capability that declares which external providers
a model syncs with, enabling auto-discovery and configuration.
"""

from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass, field
from typing import Any

from fastapi import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.integrations.types import SyncMode

# Type alias for database dependency
DbDependency = Callable[..., AsyncGenerator[AsyncSession, None]]


@dataclass(frozen=True)
class IntegrationCapability:
    """Capability for declaring external provider integrations.

    Implements the Capability protocol. Models declare WHAT they sync with,
    and the IntegrationRegistry handles HOW to connect.

    Provides:
    - Provider list (which external systems to sync with)
    - Sync mode (direction: inbound, outbound, bidirectional, manual)
    - State field mapping (which local field maps to provider status)
    - Optional sync API endpoints

    Attributes:
        providers: List of provider names this entity syncs with
        sync_mode: Direction of sync (default: BIDIRECTIONAL)
        state_field: Local field that holds status (default: "status")
        remote_entity: Entity name in provider (defaults to model class name)
        conflict_resolution: How to resolve conflicts (default: "newest_wins")
        expose_api: Whether to expose sync status/trigger endpoints

    Example:
        >>> from pattern_stack.atoms.capabilities import IntegrationCapability
        >>> from pattern_stack.atoms.integrations.types import SyncMode
        >>>
        >>> class Task(ActorPattern, IntegrationMixin):
        ...     __tablename__ = "tasks"
        ...     title = Field(str, required=True)
        ...     status = Field(str, default="draft")
        ...
        ...     class Pattern:
        ...         integration = IntegrationCapability(
        ...             providers=["linear", "jira"],
        ...             sync_mode=SyncMode.BIDIRECTIONAL,
        ...             state_field="status",
        ...         )
    """

    providers: list[str] = field(default_factory=list)
    sync_mode: SyncMode = SyncMode.BIDIRECTIONAL
    state_field: str | None = "status"
    remote_entity: str | None = None  # Defaults to model class name
    conflict_resolution: str = "newest_wins"
    expose_api: bool = True

    def configure(self, model: type) -> dict[str, Any]:
        """Return configuration for BasePattern to use.

        This is called by BasePattern's capability discovery mechanism
        to get integration metadata for the model.

        Args:
            model: The model class this capability is attached to

        Returns:
            Configuration dict with integration settings
        """
        return {
            "providers": self.providers,
            "sync_mode": self.sync_mode.value,
            "state_field": self.state_field,
            "remote_entity": self.remote_entity or model.__name__,
            "conflict_resolution": self.conflict_resolution,
        }

    def get_router(
        self,
        model: type,
        db_dependency: DbDependency | None = None,
    ) -> APIRouter | None:
        """Get the FastAPI router for sync endpoints.

        Creates a router with sync status and trigger endpoints if
        expose_api is True.

        Routes created:
        - GET /{entity_type}/{id}/sync-status - Current sync state
        - POST /{entity_type}/{id}/sync - Trigger manual sync

        Args:
            model: The model class this capability is attached to
            db_dependency: Optional custom database session dependency

        Returns:
            Configured FastAPI router, or None if expose_api is False

        Example:
            >>> class Task(ActorPattern, IntegrationMixin):
            ...     class Pattern:
            ...         integration = IntegrationCapability(providers=["linear"])
            >>>
            >>> router = Task.Pattern.integration.get_router(Task)
            >>> if router:
            ...     app.include_router(router, prefix="/tasks")
        """
        if not self.expose_api:
            return None

        # Import here to avoid circular imports
        from pattern_stack.atoms.capabilities.routers.integration import (
            create_integration_router,
        )

        return create_integration_router(
            entity_type=model.__name__,
            capability=self,
            db_dependency=db_dependency,
        )

    def __repr__(self) -> str:
        """String representation of the capability."""
        providers = ",".join(self.providers) if self.providers else "none"
        mode = self.sync_mode.value
        api = "api" if self.expose_api else "no-api"

        return f"IntegrationCapability(providers=[{providers}], mode={mode}, {api})"
