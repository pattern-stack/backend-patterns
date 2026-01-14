"""Integrations subsystem for Pattern Stack.

Provides infrastructure for syncing entities with external systems
(e.g., Linear, Jira, Salesforce). Core components:

Core Types:
- SyncRecord: Tracks entity-to-external-ID mappings
- IntegrationMixin: Marker mixin with query methods for syncable models
- SyncStatus: Enum for sync states (pending, synced, error)
- SyncMode: Enum for sync direction (inbound, outbound, bidirectional, manual)
- SyncContext: Context for loop prevention in sync operations

Configuration:
- IntegrationConfig: Top-level configuration
- ProviderConfig: Configuration for a single provider
- EntitySyncConfig: Configuration for entity-provider mapping
- RetryConfig: Retry behavior configuration

Registry:
- IntegrationRegistry: Manages providers and adapters
- configure_integrations(): Configure the singleton registry
- get_integration_registry(): Get the singleton registry
- reset_integrations(): Reset for testing

Constants:
- DEFAULTS: Default values for timing, retries, job types

Example:
    >>> from pattern_stack.atoms.integrations import (
    ...     IntegrationMixin,
    ...     SyncStatus,
    ...     SyncMode,
    ...     get_integration_registry,
    ...     configure_integrations,
    ... )
    >>> from pattern_stack.atoms.patterns import ActorPattern, Field
    >>>
    >>> class Contact(ActorPattern, IntegrationMixin):
    ...     __tablename__ = "contacts"
    ...     name = Field(str, required=True)
    ...
    >>> # Configure registry at startup
    >>> registry = get_integration_registry()
    >>> registry.register(
    ...     name="linear",
    ...     adapter_class=LinearAdapter,
    ...     config=LinearConfig(api_key="..."),
    ... )
"""

from __future__ import annotations

# Configuration
from pattern_stack.atoms.integrations.config import (
    EntitySyncConfig,
    IntegrationConfig,
    ProviderConfig,
    RetryConfig,
)

# Constants
from pattern_stack.atoms.integrations.constants import DEFAULTS, IntegrationDefaults

# Core types
from pattern_stack.atoms.integrations.mixins import IntegrationMixin
from pattern_stack.atoms.integrations.models import SyncRecord

# Registry
from pattern_stack.atoms.integrations.registry import IntegrationRegistry
from pattern_stack.atoms.integrations.types import SyncContext, SyncMode, SyncStatus

# IntegrationAdapter is in adapter.py - import directly when needed for subclassing:
# from pattern_stack.atoms.integrations.adapter import IntegrationAdapter

# Module-level singleton
_registry: IntegrationRegistry | None = None


def configure_integrations(config: IntegrationConfig | None = None) -> None:
    """Configure the integrations subsystem.

    Must be called before using get_integration_registry() if you want
    to initialize with a configuration. Can be called multiple times
    to reconfigure.

    Args:
        config: Optional IntegrationConfig with provider configurations

    Example:
        >>> from pattern_stack.atoms.integrations import (
        ...     configure_integrations,
        ...     IntegrationConfig,
        ...     ProviderConfig,
        ... )
        >>>
        >>> config = IntegrationConfig(providers=[...])
        >>> configure_integrations(config)
    """
    global _registry
    _registry = IntegrationRegistry(config)


def get_integration_registry() -> IntegrationRegistry:
    """Get the singleton IntegrationRegistry instance.

    If configure_integrations() hasn't been called, creates an
    empty registry.

    Returns:
        The singleton IntegrationRegistry

    Example:
        >>> from pattern_stack.atoms.integrations import get_integration_registry
        >>>
        >>> registry = get_integration_registry()
        >>> registry.register(name="linear", ...)
    """
    global _registry
    if _registry is None:
        _registry = IntegrationRegistry()
    return _registry


def reset_integrations() -> None:
    """Reset the integrations subsystem.

    Clears the singleton registry. Useful for testing to ensure
    clean state between tests.

    Example:
        >>> from pattern_stack.atoms.integrations import reset_integrations
        >>>
        >>> def teardown_function():
        ...     reset_integrations()
    """
    global _registry
    _registry = None


__all__ = [
    "DEFAULTS",
    "EntitySyncConfig",
    "IntegrationConfig",
    "IntegrationDefaults",
    "IntegrationMixin",
    "IntegrationRegistry",
    "ProviderConfig",
    "RetryConfig",
    "SyncContext",
    "SyncMode",
    "SyncRecord",
    "SyncStatus",
    "configure_integrations",
    "get_integration_registry",
    "reset_integrations",
]
