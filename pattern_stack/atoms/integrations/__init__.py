"""Integrations subsystem for Pattern Stack.

Provides infrastructure for syncing entities with external systems
(e.g., Jira, Salesforce). Core components:

- SyncRecord: Tracks entity-to-external-ID mappings
- IntegrationMixin: Marker mixin with query methods for syncable models
- SyncStatus: Enum for sync states (pending, synced, error)

State Resolution (Phase 2b):
- ProviderState: Tracks state/status values from external providers
- StateMapping: Maps provider states to local state values
- StateDiscoveryService: Discovers and syncs provider states
- StateMappingService: Resolves state mappings during sync operations
- auto_map_state_name: Utility for automatic state mapping

Example:
    >>> from pattern_stack.atoms.integrations import IntegrationMixin, SyncStatus
    >>> from pattern_stack.atoms.patterns import ActorPattern, Field
    >>>
    >>> class Contact(ActorPattern, IntegrationMixin):
    ...     __tablename__ = "contacts"
    ...     name = Field(str, required=True)
    ...
    >>> # Create sync record
    >>> contact = Contact(name="John Doe")
    >>> sync_record = await contact.set_sync_record(db, "jira", "PROJ-123")
    >>> assert sync_record.status == SyncStatus.PENDING.value
    ...
    >>> # Mark as synced
    >>> await contact.mark_synced(db)
    >>> sync_record = await contact.get_sync_record(db)
    >>> assert sync_record.status == SyncStatus.SYNCED.value

State Resolution Example:
    >>> from pattern_stack.atoms.integrations import (
    ...     ProviderState,
    ...     StateMapping,
    ...     StateDiscoveryService,
    ...     StateMappingService,
    ...     auto_map_state_name,
    ... )
    >>>
    >>> # Auto-map a state name
    >>> local = auto_map_state_name("In Progress")
    >>> assert local == "active"
    >>>
    >>> # Resolve state during sync
    >>> mapper = StateMappingService(db)
    >>> local_state = await mapper.resolve_inbound(
    ...     provider="linear",
    ...     entity_type="tasks",
    ...     remote_state_name="In Progress",
    ... )
"""

from pattern_stack.atoms.integrations.mixins import IntegrationMixin
from pattern_stack.atoms.integrations.models import SyncRecord
from pattern_stack.atoms.integrations.states import (
    AUTO_MAP_PATTERNS,
    DiscoveredState,
    DiscoveryResult,
    ProviderState,
    StateDiscoveryService,
    StateMapping,
    StateMappingService,
    auto_map_state_name,
)
from pattern_stack.atoms.integrations.types import SyncStatus

__all__ = [
    "AUTO_MAP_PATTERNS",
    "DiscoveredState",
    "DiscoveryResult",
    "IntegrationMixin",
    "ProviderState",
    "StateDiscoveryService",
    "StateMapping",
    "StateMappingService",
    "SyncRecord",
    "SyncStatus",
    "auto_map_state_name",
]
