"""Configuration dataclasses for the integrations subsystem.

Provides configuration structures for provider registration, entity sync,
retry behavior, and connection configuration. These are used by the
IntegrationRegistry to configure how entities sync with external providers.

Key Configuration Types:
- ConnectionConfig: Configuration for creating a Connection (Phase 4a)
- ProviderConfig: Legacy provider-based configuration
- EntitySyncConfig: Per-entity sync settings
- RetryConfig: Retry behavior for sync operations
- IntegrationConfig: Top-level configuration container

Example (Connection-Based - Recommended):
    >>> from pattern_stack.atoms.integrations.config import ConnectionConfig
    >>> from pattern_stack.atoms.integrations.adapter import IntegrationAdapter
    >>>
    >>> # Configure a connection (adapter config will be encrypted)
    >>> conn_config = ConnectionConfig(
    ...     provider_type="linear",
    ...     name="Engineering Linear",
    ...     adapter_class=LinearAdapter,
    ...     adapter_config=LinearAdapterConfig(api_key="lin_api_xxx"),
    ...     enabled=True,
    ... )

Example (Legacy Provider-Based):
    >>> from dataclasses import dataclass
    >>> from pattern_stack.atoms.integrations.config import (
    ...     IntegrationConfig,
    ...     ProviderConfig,
    ...     EntitySyncConfig,
    ...     RetryConfig,
    ... )
    >>> from pattern_stack.atoms.integrations.adapter import IntegrationAdapter
    >>>
    >>> # Define adapter with typed config
    >>> @dataclass(frozen=True)
    ... class JiraAdapterConfig:
    ...     api_token: str
    ...     base_url: str = "https://api.atlassian.com"
    ...
    >>> class JiraAdapter(IntegrationAdapter[JiraAdapterConfig]):
    ...     config_class = JiraAdapterConfig
    ...     # ... implement abstract methods
    ...
    >>> # Configure a Jira integration with typed config (no lambdas!)
    >>> jira_config = ProviderConfig(
    ...     name="jira",
    ...     adapter_class=JiraAdapter,
    ...     config=JiraAdapterConfig(api_token="secret"),
    ...     webhook_secret="my-secret",
    ...     entities={
    ...         "Task": EntitySyncConfig(
    ...             remote_entity="issue",
    ...             sync_mode="bidirectional",
    ...         ),
    ...     },
    ... )
    >>>
    >>> config = IntegrationConfig(providers=[jira_config])
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pattern_stack.atoms.integrations.adapter import IntegrationAdapter


@dataclass(frozen=True)
class RetryConfig:
    """Configuration for retry behavior on sync failures.

    Attributes:
        max_attempts: Maximum number of retry attempts (default: 3)
        backoff_multiplier: Multiplier for exponential backoff (default: 2.0)
        initial_delay_seconds: Initial delay before first retry (default: 1.0)
        max_delay_seconds: Maximum delay between retries (default: 60.0)
        retry_on_status_codes: HTTP status codes that trigger retry (default: 429, 500-599)

    Example:
        >>> config = RetryConfig(
        ...     max_attempts=5,
        ...     backoff_multiplier=1.5,
        ...     initial_delay_seconds=0.5,
        ... )
    """

    max_attempts: int = 3
    backoff_multiplier: float = 2.0
    initial_delay_seconds: float = 1.0
    max_delay_seconds: float = 60.0
    retry_on_status_codes: tuple[int, ...] = (429, 500, 502, 503, 504)

    def get_delay(self, attempt: int) -> float:
        """Calculate delay for a given attempt number.

        Uses exponential backoff: initial_delay * (multiplier ^ attempt)
        Capped at max_delay_seconds.

        Args:
            attempt: The attempt number (0-indexed)

        Returns:
            Delay in seconds before the next retry
        """
        delay = self.initial_delay_seconds * (self.backoff_multiplier**attempt)
        return min(delay, self.max_delay_seconds)


@dataclass(frozen=True)
class FieldValueMapping:
    """Bidirectional value transforms for a single field.

    Handles mapping values between local and remote representations.
    Auto-inverts one-to-one mappings; requires explicit to_remote for many-to-one.

    Attributes:
        to_local: Mapping from remote values to local values (for pull operations)
        to_remote: Mapping from local values to remote values (for push operations).
            If None and to_local is one-to-one, auto-inverted from to_local.
        default_local: Fallback value when remote value not found in to_local
        default_remote: Fallback value when local value not found in to_remote

    Example (One-to-one - auto-inverts):
        >>> priority = FieldValueMapping(
        ...     to_local={0: "none", 1: "urgent", 2: "high"},
        ...     default_local="none",
        ...     default_remote=0,
        ... )
        >>> priority.map_to_local(1)
        'urgent'
        >>> priority.map_to_remote("high")
        2

    Example (Many-to-one - explicit to_remote):
        >>> status = FieldValueMapping(
        ...     to_local={"Done": "done", "Completed": "done"},
        ...     to_remote={"done": "Done"},
        ...     default_local="todo",
        ...     default_remote="Backlog",
        ... )
    """

    to_local: dict[Any, Any] = field(default_factory=dict)
    to_remote: dict[Any, Any] | None = None
    default_local: Any = None
    default_remote: Any = None

    def get_to_remote(self) -> dict[Any, Any]:
        """Get remote mapping, auto-inverting only if safe (one-to-one)."""
        if self.to_remote is not None:
            return self.to_remote

        # Check if to_local is one-to-one (safe to invert)
        values = list(self.to_local.values())
        if len(values) != len(set(values)):
            # Many-to-one: can't safely invert
            return {}

        return {v: k for k, v in self.to_local.items()}

    def map_to_local(self, remote_value: Any) -> Any:
        """Map a remote value to local, using default if not found."""
        return self.to_local.get(remote_value, self.default_local)

    def map_to_remote(self, local_value: Any) -> Any:
        """Map a local value to remote, using default if not found."""
        to_remote = self.get_to_remote()
        return to_remote.get(local_value, self.default_remote)


@dataclass(frozen=True)
class EntitySyncConfig:
    """Configuration for syncing a specific entity type with a provider.

    Defines how a local entity maps to a remote entity, including
    sync direction, conflict resolution, and field mappings.

    Attributes:
        remote_entity: Name of the entity in the external system (e.g., "issue", "contact")
        sync_mode: Sync direction - "inbound", "outbound", or "bidirectional"
        conflict_resolution: How to resolve conflicts - "local_wins", "remote_wins", "newest_wins"
        field_mapping: Optional dict mapping local field names to remote field names
        state_field: Local field that holds status/state (default: "status")
        enabled: Whether this entity sync is enabled (default: True)

    Example:
        >>> config = EntitySyncConfig(
        ...     remote_entity="issue",
        ...     sync_mode="bidirectional",
        ...     conflict_resolution="newest_wins",
        ...     field_mapping={"title": "summary", "description": "body"},
        ... )
    """

    remote_entity: str
    sync_mode: str = "bidirectional"
    conflict_resolution: str = "newest_wins"
    field_mapping: dict[str, str] = field(default_factory=dict)
    value_mapping: dict[str, FieldValueMapping] = field(default_factory=dict)
    state_field: str = "status"
    enabled: bool = True

    def __post_init__(self) -> None:
        """Validate configuration values."""
        valid_sync_modes = {"inbound", "outbound", "bidirectional"}
        if self.sync_mode not in valid_sync_modes:
            raise ValueError(
                f"sync_mode must be one of {valid_sync_modes}, got {self.sync_mode!r}"
            )

        valid_resolutions = {"local_wins", "remote_wins", "newest_wins"}
        if self.conflict_resolution not in valid_resolutions:
            raise ValueError(
                f"conflict_resolution must be one of {valid_resolutions}, "
                f"got {self.conflict_resolution!r}"
            )


@dataclass
class ProviderConfig:
    """Configuration for an external provider integration.

    Defines everything needed to integrate with an external provider:
    the adapter class, typed config, entity mappings, and retry behavior.

    Uses typed config pattern instead of adapter_factory for:
    - Full type safety (mypy validates config fields)
    - Clean syntax (no lambdas)
    - Self-documenting API

    Attributes:
        name: Unique provider name (e.g., "jira", "salesforce", "linear")
        adapter_class: The adapter class (not instance) to use
        config: Typed config instance matching adapter_class.config_class
        webhook_secret: Secret for validating webhook signatures (optional)
        entities: Dict mapping local entity types to their sync configuration
        retry_config: Retry behavior for failed sync operations (optional)
        enabled: Whether this provider is enabled (default: True)

    Example:
        >>> @dataclass(frozen=True)
        ... class JiraAdapterConfig:
        ...     api_token: str
        ...     base_url: str = "https://api.atlassian.com"
        ...
        >>> config = ProviderConfig(
        ...     name="jira",
        ...     adapter_class=JiraAdapter,
        ...     config=JiraAdapterConfig(api_token="secret"),
        ...     webhook_secret="whsec_...",
        ...     entities={
        ...         "Task": EntitySyncConfig(remote_entity="issue"),
        ...         "Contact": EntitySyncConfig(remote_entity="user"),
        ...     },
        ...     retry_config=RetryConfig(max_attempts=5),
        ... )
    """

    name: str
    adapter_class: type[IntegrationAdapter[Any]]
    config: Any  # Typed config instance (validated against adapter_class.config_class)
    webhook_secret: str | None = None
    entities: dict[str, EntitySyncConfig] = field(default_factory=dict)
    retry_config: RetryConfig | None = None
    enabled: bool = True

    def __post_init__(self) -> None:
        """Validate configuration values."""
        if not self.name:
            raise ValueError("Provider name cannot be empty")

        if not self.name.replace("_", "").replace("-", "").isalnum():
            raise ValueError(
                f"Provider name must be alphanumeric (with _ or -), got {self.name!r}"
            )

        # Validate config type matches adapter's config_class
        expected_type = getattr(self.adapter_class, "config_class", None)
        if expected_type is not None and not isinstance(self.config, expected_type):
            raise TypeError(
                f"config must be {expected_type.__name__}, "
                f"got {type(self.config).__name__}"
            )


@dataclass
class IntegrationConfig:
    """Top-level configuration for the integrations subsystem.

    Contains the list of all configured providers. Pass this to
    configure_integrations() at application startup.

    Attributes:
        providers: List of provider configurations
        default_retry_config: Default retry config for providers without one

    Example:
        >>> config = IntegrationConfig(
        ...     providers=[jira_config, salesforce_config],
        ...     default_retry_config=RetryConfig(max_attempts=3),
        ... )
        >>> configure_integrations(config)
    """

    providers: list[ProviderConfig] = field(default_factory=list)
    default_retry_config: RetryConfig = field(default_factory=RetryConfig)

    def get_provider(self, name: str) -> ProviderConfig | None:
        """Get a provider configuration by name.

        Args:
            name: Provider name to look up

        Returns:
            ProviderConfig if found, None otherwise
        """
        for provider in self.providers:
            if provider.name == name:
                return provider
        return None

    def get_enabled_providers(self) -> list[ProviderConfig]:
        """Get all enabled provider configurations.

        Returns:
            List of enabled ProviderConfig instances
        """
        return [p for p in self.providers if p.enabled]


@dataclass
class ConnectionConfig:
    """Configuration for creating a Connection.

    Used to create Connection instances with proper encryption of adapter
    configurations. This is the recommended way to configure integrations
    in Phase 4a+ (connection-centric design).

    Key differences from ProviderConfig:
    - Connection-centric: Each config creates one Connection
    - Multi-instance: Can have multiple connections of same provider type
    - Encrypted: adapter_config will be encrypted before storage
    - Auto-generated webhook_path: Optional, generated if not provided

    Attributes:
        provider_type: Provider type identifier (e.g., "linear", "jira")
        name: Human-readable connection name (e.g., "Engineering Linear")
        adapter_class: The adapter class to use for this connection
        adapter_config: Typed config for the adapter (will be encrypted)
        webhook_path: URL-safe slug for webhooks (auto-generated if None)
            Must contain only letters, numbers, hyphens, underscores
        enabled: Whether this connection is active (default: True)

    Example:
        >>> from dataclasses import dataclass
        >>> from pattern_stack.atoms.integrations.config import ConnectionConfig
        >>> from pattern_stack.atoms.integrations.adapter import IntegrationAdapter
        >>>
        >>> @dataclass(frozen=True)
        ... class LinearAdapterConfig:
        ...     api_key: str
        ...     webhook_secret: str
        ...
        >>> conn_config = ConnectionConfig(
        ...     provider_type="linear",
        ...     name="Engineering Linear",
        ...     adapter_class=LinearAdapter,
        ...     adapter_config=LinearAdapterConfig(
        ...         api_key="lin_api_xxx",
        ...         webhook_secret="whsec_xxx",
        ...     ),
        ...     webhook_path="eng_linear",  # Optional - auto-generated if None
        ...     enabled=True,
        ... )
    """

    provider_type: str
    name: str
    adapter_class: type[IntegrationAdapter[Any]]
    adapter_config: Any  # Typed config instance - will be encrypted before storage
    webhook_path: str | None = None  # Auto-generated if None
    enabled: bool = True

    def __post_init__(self) -> None:
        """Validate configuration values."""
        if not self.provider_type:
            raise ValueError("provider_type cannot be empty")

        if not self.provider_type.replace("_", "").replace("-", "").isalnum():
            raise ValueError(
                f"provider_type must be alphanumeric (with _ or -), "
                f"got {self.provider_type!r}"
            )

        if not self.name:
            raise ValueError("name cannot be empty")

        # Validate webhook_path format if provided
        if self.webhook_path is not None:
            if not self.webhook_path:
                raise ValueError("webhook_path cannot be empty if provided")
            if not self.webhook_path.replace("_", "").replace("-", "").isalnum():
                raise ValueError(
                    f"webhook_path must be URL-safe (letters, numbers, -, _), "
                    f"got {self.webhook_path!r}"
                )

        # Validate config type matches adapter's config_class
        expected_type = getattr(self.adapter_class, "config_class", None)
        if expected_type is not None and not isinstance(
            self.adapter_config, expected_type
        ):
            raise TypeError(
                f"adapter_config must be {expected_type.__name__}, "
                f"got {type(self.adapter_config).__name__}"
            )
