"""SyncCapability for declarative protocol-based sync configuration.

This module provides a capability that declares which protocols a model
implements and which providers handle those protocols. Uses convention-based
field matching - if a model field name matches a protocol's canonical field,
it's automatically synced.

Key concepts:
- **Protocol**: Defines what syncs (TaskProtocol, DocumentProtocol)
- **Provider**: Defines where it syncs (Linear, Jira, Notion)
- **Bindings**: Maps protocols to providers
- **Convention**: Field name matches protocol field → auto-synced

Example:
    >>> from pattern_stack.atoms.capabilities import SyncCapability
    >>> from pattern_stack.atoms.integrations.protocols import TaskProtocol
    >>>
    >>> class Task(BasePattern, IntegrationMixin):
    ...     title = Field(str)       # Matches TaskFields.title → synced
    ...     status = Field(str)      # Matches TaskFields.status → synced
    ...     internal_notes = Field(str)  # NOT in TaskFields → not synced
    ...
    ...     class Pattern:
    ...         sync = SyncCapability(
    ...             bindings={TaskProtocol: ["linear"]},
    ...         )
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from fastapi import APIRouter

# Type alias for database dependency
DbDependency = Callable[..., AsyncGenerator[AsyncSession, None]]


@dataclass(frozen=True)
class SyncCapability:
    """Protocol-binding capability for declarative sync configuration.

    Implements the Capability protocol. Models declare WHAT they sync with
    (via protocol bindings), and the IntegrationRegistry handles HOW to connect.

    Unlike the older IntegrationCapability which was provider-centric,
    SyncCapability is protocol-centric:
    - Protocol = what syncs (defines canonical fields)
    - Provider = where it syncs (Linear, Jira, etc.)
    - Convention: if model field name matches protocol field → synced

    Attributes:
        bindings: Maps protocols to provider lists.
            Example: {TaskProtocol: ["linear", "jira"]}
        expose_api: Whether to expose sync status/trigger endpoints
        conflict_resolution: How to resolve sync conflicts
            Options: "newest_wins", "local_wins", "remote_wins"
        field_overrides: Optional explicit field mapping for non-matching names.
            Example: {"local_name": "protocol_name"}

    Example:
        >>> class Task(BasePattern, IntegrationMixin):
        ...     title = Field(str)
        ...     status = Field(str)
        ...
        ...     class Pattern:
        ...         sync = SyncCapability(
        ...             bindings={TaskProtocol: ["linear"]},
        ...         )
        >>>
        >>> # Multi-protocol model
        >>> class TaskDocument(BasePattern, IntegrationMixin):
        ...     title = Field(str)
        ...     status = Field(str)
        ...     content = Field(str)
        ...
        ...     class Pattern:
        ...         sync = SyncCapability(
        ...             bindings={
        ...                 TaskProtocol: ["linear"],
        ...                 DocumentProtocol: ["notion"],
        ...             },
        ...         )
    """

    bindings: dict[type, list[str]] = field(default_factory=dict)
    expose_api: bool = True
    conflict_resolution: str = "newest_wins"
    field_overrides: dict[str, str] = field(default_factory=dict)

    @property
    def providers(self) -> list[str]:
        """Get all unique providers from bindings.

        Returns:
            Deduplicated list of provider names
        """
        all_providers: set[str] = set()
        for provider_list in self.bindings.values():
            all_providers.update(provider_list)
        return sorted(all_providers)

    @property
    def protocols(self) -> list[type]:
        """Get all protocols from bindings.

        Returns:
            List of protocol types
        """
        return list(self.bindings.keys())

    def get_providers_for_protocol(self, protocol: type) -> list[str]:
        """Get providers that handle a specific protocol.

        Args:
            protocol: The protocol type to look up

        Returns:
            List of provider names, or empty list if not bound
        """
        return self.bindings.get(protocol, [])

    def get_synced_fields(self, model: type, protocol: type) -> list[str]:
        """Get model fields that match protocol's canonical fields.

        Uses convention-based matching: if a model field name matches
        a protocol's canonical field name, it's considered synced.

        Field overrides are applied after convention matching.

        Args:
            model: The model class to inspect
            protocol: The protocol to match against

        Returns:
            Sorted list of field names that will be synced
        """
        from pattern_stack.atoms.integrations.protocols import get_synced_fields

        synced = get_synced_fields(model, protocol)

        # Apply field overrides (local_name -> protocol_name)
        for local_name, protocol_name in self.field_overrides.items():
            if protocol_name in synced:
                # Replace protocol name with local name
                synced = [local_name if f == protocol_name else f for f in synced]

        return synced

    def configure(self, model: type) -> dict[str, Any]:
        """Return configuration for BasePattern to use.

        This is called by BasePattern's capability discovery mechanism
        to get sync metadata for the model.

        Args:
            model: The model class this capability is attached to

        Returns:
            Configuration dict with sync settings
        """
        return {
            "bindings": {
                proto.__name__: providers for proto, providers in self.bindings.items()
            },
            "providers": self.providers,
            "conflict_resolution": self.conflict_resolution,
            "field_overrides": self.field_overrides,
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
            >>> class Task(BasePattern, IntegrationMixin):
            ...     class Pattern:
            ...         sync = SyncCapability(bindings={TaskProtocol: ["linear"]})
            >>>
            >>> router = Task.Pattern.sync.get_router(Task)
            >>> if router:
            ...     app.include_router(router, prefix="/tasks")
        """
        if not self.expose_api:
            return None

        # Import here to avoid circular imports
        from pattern_stack.atoms.capabilities.routers.sync import (
            create_sync_router,
        )

        return create_sync_router(
            entity_type=model.__name__,
            capability=self,
            db_dependency=db_dependency,
        )

    def __repr__(self) -> str:
        """String representation of the capability."""
        protocols = ", ".join(p.__name__ for p in self.protocols) or "none"
        providers = ", ".join(self.providers) or "none"
        api = "api" if self.expose_api else "no-api"

        return (
            f"SyncCapability(protocols=[{protocols}], providers=[{providers}], {api})"
        )


# Backward compatibility alias
# TODO: Deprecate in future version
IntegrationCapability = SyncCapability
