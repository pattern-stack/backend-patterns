"""Integrations subsystem for Pattern Stack.

Provides infrastructure for syncing entities with external systems
(e.g., Jira, Salesforce). Core components:

Phase 2 (Core Sync):
- SyncRecord: Tracks entity-to-external-ID mappings
- IntegrationMixin: Marker mixin with query methods for syncable models
- SyncStatus: Enum for sync states (pending, synced, error)

Phase 2b (State Resolution):
- ProviderState: Tracks state/status values from external providers
- StateMapping: Maps provider states to local state values
- StateDiscoveryService: Discovers and syncs provider states
- StateMappingService: Resolves state mappings during sync operations
- auto_map_state_name: Utility for automatic state mapping

Phase 3 (Registry):
- IntegrationConfig: Top-level configuration for providers
- ProviderConfig: Configuration for a single provider
- EntitySyncConfig: Configuration for syncing an entity type
- RetryConfig: Retry behavior configuration
- IntegrationRegistry: Registry for managing providers and adapters
- configure_integrations(): Configure the integrations subsystem
- get_integration_registry(): Get the singleton registry instance
- reset_integrations(): Reset for testing

Example:
    >>> from pattern_stack.atoms.integrations import (
    ...     IntegrationMixin,
    ...     SyncStatus,
    ...     configure_integrations,
    ...     IntegrationConfig,
    ...     ProviderConfig,
    ...     EntitySyncConfig,
    ... )
    >>>
    >>> # Configure integrations at startup
    >>> config = IntegrationConfig(
    ...     providers=[
    ...         ProviderConfig(
    ...             name="jira",
    ...             adapter_factory=lambda: JiraAdapter(),
    ...             entities={"Task": EntitySyncConfig(remote_entity="issue")},
    ...         ),
    ...     ],
    ... )
    >>> configure_integrations(config)
    >>>
    >>> # Get the registry
    >>> registry = get_integration_registry()
    >>> adapter = registry.get_adapter("jira")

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

from __future__ import annotations

from pattern_stack.atoms.integrations.config import (
    EntitySyncConfig,
    IntegrationConfig,
    ProviderConfig,
    RetryConfig,
)
from pattern_stack.atoms.integrations.mixins import IntegrationMixin
from pattern_stack.atoms.integrations.models import SyncRecord
from pattern_stack.atoms.integrations.registry import IntegrationRegistry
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
    "EntitySyncConfig",
    "IntegrationConfig",
    "IntegrationMixin",
    "IntegrationRegistry",
    "ProviderConfig",
    "ProviderState",
    "RetryConfig",
    "StateDiscoveryService",
    "StateMapping",
    "StateMappingService",
    "SyncRecord",
    "SyncStatus",
    "auto_map_state_name",
    "configure_integrations",
    "get_integration_registry",
    "reset_integrations",
]

# Module-level singleton state
_registry: IntegrationRegistry | None = None
_config: IntegrationConfig | None = None


def configure_integrations(config: IntegrationConfig | None = None) -> None:
    """Configure the integrations subsystem.

    Call this at application startup to initialize the integration registry
    with provider configurations.

    Args:
        config: Integration configuration with providers (defaults to empty config)

    Example:
        # Empty configuration (no providers)
        configure_integrations()

        # With providers
        configure_integrations(IntegrationConfig(
            providers=[
                ProviderConfig(
                    name="jira",
                    adapter_factory=lambda: JiraAdapter(),
                    entities={"Task": EntitySyncConfig(remote_entity="issue")},
                ),
            ],
        ))
    """
    global _registry, _config

    _config = config or IntegrationConfig()
    _registry = IntegrationRegistry(_config)


def get_integration_registry() -> IntegrationRegistry:
    """Get the configured integration registry.

    Returns the singleton registry instance. If not configured,
    automatically configures with default settings (empty config).

    Returns:
        The configured IntegrationRegistry

    Example:
        registry = get_integration_registry()
        providers = registry.list_providers()
    """
    global _registry

    if _registry is None:
        configure_integrations()

    # Type assertion for mypy - we know _registry is set after configure
    assert _registry is not None
    return _registry


def reset_integrations() -> None:
    """Reset the integrations subsystem for testing.

    Clears the singleton instance so configure_integrations() can be called again.
    This should only be used in tests.
    """
    global _registry, _config
    _registry = None
    _config = None
