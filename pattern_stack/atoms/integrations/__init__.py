"""Integrations subsystem for Pattern Stack.

Provides infrastructure for syncing entities with external systems
(e.g., Linear, Jira, Salesforce). Core components:

Core Types:
- Connection: A configured connection to an external provider (Phase 4a+)
- SyncRecord: Tracks entity-to-external-ID mappings
- WebhookEvent: Tracks webhook deduplication and processing
- IntegrationMixin: Marker mixin with query methods for syncable models
- SyncStatus: Enum for sync states (pending, synced, error)
- SyncMode: Enum for sync direction (inbound, outbound, bidirectional, manual)
- SyncContext: Context for loop prevention in sync operations
- ConnectionStatus: Enum for connection lifecycle (pending, active, inactive, error)
- WebhookEventStatus: Enum for webhook processing (received, queued, processing, completed, failed)

Protocols (for SyncCapability):
- TaskProtocol/TaskFields: Canonical fields for task/issue sync
- DocumentProtocol/DocumentFields: Canonical fields for document/page sync
- get_synced_fields(): Find model fields matching a protocol

Configuration:
- ConnectionConfig: Configuration for creating a Connection (Phase 4a+)
- IntegrationConfig: Top-level configuration
- ProviderConfig: Configuration for a single provider (legacy)
- EntitySyncConfig: Configuration for entity-provider mapping
- RetryConfig: Retry behavior configuration

Registry:
- IntegrationRegistry: Manages providers, connections, and adapters
- configure_integrations(): Configure the singleton registry
- get_integration_registry(): Get the singleton registry
- reset_integrations(): Reset for testing

Encryption:
- encrypt_config(): Encrypt adapter config for storage
- decrypt_config(): Decrypt adapter config for use
- generate_key(): Generate encryption key
- rotate_key(): Re-encrypt config with new key for key rotation

Constants:
- DEFAULTS: Default values for timing, retries, job types

Example (Connection-Based - Phase 4a+):
    >>> from pattern_stack.atoms.integrations import (
    ...     Connection,
    ...     ConnectionConfig,
    ...     encrypt_config,
    ...     generate_key,
    ... )
    >>>
    >>> # Create encryption key (store securely!)
    >>> key = generate_key()
    >>>
    >>> # Create a connection
    >>> connection = Connection(
    ...     provider="linear",
    ...     name="Engineering Linear",
    ...     webhook_path="eng_linear",
    ...     config_encrypted=encrypt_config({"api_key": "lin_xxx"}, key),
    ...     enabled=True,
    ... )

Example (Protocol-Based):
    >>> from pattern_stack.atoms.integrations import IntegrationMixin, TaskProtocol
    >>> from pattern_stack.atoms.capabilities import SyncCapability
    >>> from pattern_stack.atoms.patterns import ActorPattern, Field
    >>>
    >>> class Task(ActorPattern, IntegrationMixin):
    ...     __tablename__ = "tasks"
    ...     title = Field(str)    # Matches TaskFields.title → synced
    ...     status = Field(str)   # Matches TaskFields.status → synced
    ...
    ...     class Pattern:
    ...         sync = SyncCapability(bindings={TaskProtocol: ["linear"]})
"""

from __future__ import annotations

# Adapter types (import IntegrationAdapter directly when subclassing)
from pattern_stack.atoms.integrations.adapter import DiscoveredState, PushResult

# Configuration
from pattern_stack.atoms.integrations.config import (
    ConnectionConfig,
    EntitySyncConfig,
    FieldValueMapping,
    IntegrationConfig,
    ProviderConfig,
    RetryConfig,
)

# Constants
from pattern_stack.atoms.integrations.constants import DEFAULTS, IntegrationDefaults

# Encryption
from pattern_stack.atoms.integrations.encryption import (
    ConfigEncryptionError,
    decrypt_config,
    encrypt_config,
    generate_key,
    rotate_key,
)

# Handlers
from pattern_stack.atoms.integrations.handlers import (
    handle_cleanup_webhooks,
    handle_sync_inbound,
    register_integration_handlers,
)

# Mapper
from pattern_stack.atoms.integrations.mapper import EntityMapper, create_mapper

# Core types
from pattern_stack.atoms.integrations.mixins import IntegrationMixin
from pattern_stack.atoms.integrations.models import Connection, SyncRecord, WebhookEvent

# Protocols
from pattern_stack.atoms.integrations.protocols import (
    DocumentFields,
    DocumentProtocol,
    TaskFields,
    TaskProtocol,
    get_protocol_field_names,
    get_synced_fields,
    register_protocol,
)

# Registry
from pattern_stack.atoms.integrations.registry import IntegrationRegistry

# Router
from pattern_stack.atoms.integrations.router import create_webhook_router
from pattern_stack.atoms.integrations.types import (
    ConnectionStatus,
    SyncContext,
    SyncMode,
    SyncStatus,
    WebhookEventStatus,
)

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
    "ConfigEncryptionError",
    "Connection",
    "ConnectionConfig",
    "ConnectionStatus",
    "DiscoveredState",
    "DocumentFields",
    "DocumentProtocol",
    "EntityMapper",
    "EntitySyncConfig",
    "FieldValueMapping",
    "IntegrationConfig",
    "IntegrationDefaults",
    "IntegrationMixin",
    "IntegrationRegistry",
    "ProviderConfig",
    "PushResult",
    "RetryConfig",
    "SyncContext",
    "SyncMode",
    "SyncRecord",
    "SyncStatus",
    "TaskFields",
    "TaskProtocol",
    "WebhookEvent",
    "WebhookEventStatus",
    "configure_integrations",
    "create_mapper",
    "create_webhook_router",
    "decrypt_config",
    "encrypt_config",
    "generate_key",
    "get_integration_registry",
    "get_protocol_field_names",
    "get_synced_fields",
    "handle_cleanup_webhooks",
    "handle_sync_inbound",
    "register_integration_handlers",
    "register_protocol",
    "reset_integrations",
    "rotate_key",
]
