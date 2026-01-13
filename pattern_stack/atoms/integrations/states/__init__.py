"""State resolution subsystem for Pattern Stack integrations.

Provides infrastructure for mapping provider states (e.g., Linear's "In Progress",
Jira's "Done") to local states ("active", "done") with automatic discovery and
configurable mappings.

Core Components:
- ProviderState: Tracks state values discovered from external providers
- StateMapping: Maps provider states to local state values
- StateDiscoveryService: Discovers and syncs provider states
- StateMappingService: Resolves state mappings during sync operations
- auto_map_state_name: Utility for automatic state mapping

Example:
    >>> from pattern_stack.atoms.integrations.states import (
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
    >>> # Discover states from provider
    >>> discovery = StateDiscoveryService(db)
    >>> result = await discovery.discover_states("linear", "tasks", states)
    >>>
    >>> # Resolve state during sync
    >>> mapper = StateMappingService(db)
    >>> local_state = await mapper.resolve_inbound(
    ...     provider="linear",
    ...     entity_type="tasks",
    ...     remote_state_name="In Progress",
    ... )
"""

from pattern_stack.atoms.integrations.states.discovery import (
    DiscoveredState,
    DiscoveryResult,
    StateDiscoveryService,
)
from pattern_stack.atoms.integrations.states.mapper import StateMappingService
from pattern_stack.atoms.integrations.states.models import ProviderState, StateMapping
from pattern_stack.atoms.integrations.states.patterns import (
    AUTO_MAP_PATTERNS,
    auto_map_state_name,
)

__all__ = [
    "AUTO_MAP_PATTERNS",
    "DiscoveredState",
    "DiscoveryResult",
    "ProviderState",
    "StateDiscoveryService",
    "StateMapping",
    "StateMappingService",
    "auto_map_state_name",
]
