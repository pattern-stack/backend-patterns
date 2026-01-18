"""Integration registry for managing provider adapters and connections.

Provides the IntegrationRegistry class which manages:
- Provider configurations (legacy API for backward compatibility)
- Connection configurations (Phase 4a+ connection-centric design)
- Adapter instances (lazily instantiated)

The registry supports two modes:
1. Provider-based (legacy): Register by provider name, get adapter by name
2. Connection-based (Phase 4a+): Register connections, get adapter by connection_id

Example (Legacy Provider-Based):
    >>> from dataclasses import dataclass
    >>> from pattern_stack.atoms.integrations import get_integration_registry
    >>> from pattern_stack.atoms.integrations.adapter import IntegrationAdapter
    >>>
    >>> @dataclass(frozen=True)
    ... class MockConfig:
    ...     api_key: str
    ...
    >>> class MockAdapter(IntegrationAdapter[MockConfig]):
    ...     config_class = MockConfig
    ...     # ... implement abstract methods
    ...
    >>> registry = get_integration_registry()
    >>> registry.register(
    ...     name="mock",
    ...     adapter_class=MockAdapter,
    ...     config=MockConfig(api_key="secret"),
    ... )
    >>> adapter = registry.get_adapter("mock")

Example (Connection-Based - Phase 4a+):
    >>> from uuid import UUID
    >>> from pattern_stack.atoms.integrations.models import Connection
    >>>
    >>> # Register a connection (from database)
    >>> registry.register_connection(connection, MockAdapter)
    >>>
    >>> # Get adapter by connection_id
    >>> adapter = registry.get_adapter_for_connection(connection.id)
    >>>
    >>> # Look up connection by webhook path
    >>> conn = registry.get_connection_by_webhook_path("eng_linear")
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pattern_stack.atoms.integrations.config import (
    EntitySyncConfig,
    IntegrationConfig,
    ProviderConfig,
    RetryConfig,
)

if TYPE_CHECKING:
    from uuid import UUID

    from pattern_stack.atoms.integrations.adapter import IntegrationAdapter
    from pattern_stack.atoms.integrations.models import Connection


class IntegrationRegistry:
    """Registry for managing integration providers, connections, and adapters.

    The registry holds provider configurations and connection registrations,
    managing the lifecycle of adapter instances. Adapters are lazily
    instantiated from their class + typed config when first requested.

    Supports two modes:
    1. Provider-based (legacy): Register by provider name, get adapter by name
    2. Connection-based (Phase 4a+): Register connections, get adapter by UUID

    Thread Safety:
        The registry is not thread-safe. In async contexts, this is typically
        fine as long as configuration happens at startup before concurrent
        access begins.

    Example (Legacy Provider-Based):
        >>> from dataclasses import dataclass
        >>>
        >>> @dataclass(frozen=True)
        ... class JiraConfig:
        ...     api_token: str
        ...
        >>> registry = IntegrationRegistry()
        >>> registry.register(
        ...     name="jira",
        ...     adapter_class=JiraAdapter,
        ...     config=JiraConfig(api_token="secret"),
        ...     entities={"Task": EntitySyncConfig(remote_entity="issue")},
        ... )
        >>> adapter = registry.get_adapter("jira")

    Example (Connection-Based - Phase 4a+):
        >>> registry = IntegrationRegistry()
        >>> registry.register_connection(connection, JiraAdapter)
        >>> adapter = registry.get_adapter_for_connection(connection.id)
        >>> conn = registry.get_connection_by_webhook_path("eng_jira")
    """

    def __init__(self, config: IntegrationConfig | None = None) -> None:
        """Initialize the registry.

        Args:
            config: Optional initial configuration with providers
        """
        # Legacy provider-based storage
        self._providers: dict[str, ProviderConfig] = {}
        self._adapters: dict[str, Any] = {}  # Lazy-loaded adapter instances (by name)

        # Connection-based storage (Phase 4a+)
        self._connections: dict[UUID, Connection] = {}  # By connection ID
        self._connection_adapters: dict[UUID, Any] = {}  # Lazy-loaded (by conn ID)
        self._adapter_classes: dict[UUID, type[IntegrationAdapter[Any]]] = {}
        self._webhook_path_index: dict[str, UUID] = {}  # webhook_path -> conn ID

        self._default_retry_config = RetryConfig()

        if config:
            self._default_retry_config = config.default_retry_config
            for provider in config.providers:
                self._providers[provider.name] = provider

    def register(
        self,
        name: str,
        adapter_class: type[IntegrationAdapter[Any]],
        config: Any,
        *,
        webhook_secret: str | None = None,
        entities: dict[str, EntitySyncConfig] | None = None,
        retry_config: RetryConfig | None = None,
        enabled: bool = True,
    ) -> None:
        """Register a provider with the registry.

        Uses typed config pattern for type-safe adapter configuration.
        The config must be an instance of adapter_class.config_class.

        Args:
            name: Unique provider name (e.g., "jira", "salesforce")
            adapter_class: The adapter class (not instance) to use
            config: Typed config instance for the adapter
            webhook_secret: Secret for webhook signature validation
            entities: Dict mapping entity types to sync configuration
            retry_config: Retry behavior for this provider
            enabled: Whether this provider is enabled

        Raises:
            ValueError: If a provider with this name is already registered
            TypeError: If config type doesn't match adapter_class.config_class

        Example:
            >>> @dataclass(frozen=True)
            ... class JiraConfig:
            ...     api_token: str
            ...
            >>> registry.register(
            ...     name="jira",
            ...     adapter_class=JiraAdapter,
            ...     config=JiraConfig(api_token="secret"),
            ...     webhook_secret="whsec_...",
            ...     entities={"Task": EntitySyncConfig(remote_entity="issue")},
            ... )
        """
        if name in self._providers:
            raise ValueError(f"Provider {name!r} is already registered")

        provider = ProviderConfig(
            name=name,
            adapter_class=adapter_class,
            config=config,
            webhook_secret=webhook_secret,
            entities=entities or {},
            retry_config=retry_config,
            enabled=enabled,
        )
        self._providers[name] = provider

    def unregister(self, name: str) -> bool:
        """Unregister a provider from the registry.

        Also removes any cached adapter instance.

        Args:
            name: Provider name to unregister

        Returns:
            True if provider was removed, False if not found
        """
        if name in self._providers:
            del self._providers[name]
            self._adapters.pop(name, None)
            return True
        return False

    def get_adapter(self, provider: str) -> IntegrationAdapter[Any]:
        """Get an adapter instance for a provider.

        Adapters are lazily instantiated from their class + typed config
        on first access. Subsequent calls return the same instance.

        Args:
            provider: Provider name

        Returns:
            The adapter instance with typed config

        Raises:
            KeyError: If provider is not registered
            RuntimeError: If provider is disabled
        """
        if provider not in self._providers:
            raise KeyError(f"Provider {provider!r} is not registered")

        provider_config = self._providers[provider]
        if not provider_config.enabled:
            raise RuntimeError(f"Provider {provider!r} is disabled")

        # Lazy instantiation from class + config
        if provider not in self._adapters:
            self._adapters[provider] = provider_config.adapter_class(
                provider_config.config
            )

        # Cast needed because _adapters stores Any for flexibility
        adapter: IntegrationAdapter[Any] = self._adapters[provider]
        return adapter

    def get_provider_config(self, provider: str) -> ProviderConfig | None:
        """Get the full configuration for a provider.

        Args:
            provider: Provider name

        Returns:
            ProviderConfig if found, None otherwise
        """
        return self._providers.get(provider)

    def get_entity_config(
        self, provider: str, entity_type: str
    ) -> EntitySyncConfig | None:
        """Get sync configuration for a specific entity type.

        Args:
            provider: Provider name
            entity_type: Local entity type (e.g., "Task", "Contact")

        Returns:
            EntitySyncConfig if found, None otherwise
        """
        config = self._providers.get(provider)
        if config is None:
            return None

        return config.entities.get(entity_type)

    def get_webhook_secret(self, provider: str) -> str | None:
        """Get the webhook secret for a provider.

        Args:
            provider: Provider name

        Returns:
            Webhook secret if configured, None otherwise
        """
        config = self._providers.get(provider)
        if config is None:
            return None

        return config.webhook_secret

    def get_retry_config(self, provider: str) -> RetryConfig:
        """Get the retry configuration for a provider.

        Returns the provider's retry config if set, otherwise
        the default retry config.

        Args:
            provider: Provider name

        Returns:
            RetryConfig for this provider
        """
        config = self._providers.get(provider)
        if config and config.retry_config:
            return config.retry_config

        return self._default_retry_config

    def list_providers(self, *, include_disabled: bool = False) -> list[str]:
        """List all registered provider names.

        Args:
            include_disabled: If True, include disabled providers

        Returns:
            List of provider names
        """
        if include_disabled:
            return list(self._providers.keys())

        return [name for name, config in self._providers.items() if config.enabled]

    def list_entities(self, provider: str) -> list[str]:
        """List all entity types configured for a provider.

        Args:
            provider: Provider name

        Returns:
            List of entity type names, empty list if provider not found
        """
        config = self._providers.get(provider)
        if config is None:
            return []

        return list(config.entities.keys())

    def is_entity_syncable(
        self,
        provider: str,
        entity_type: str,
        *,
        check_enabled: bool = True,
    ) -> bool:
        """Check if an entity type is syncable with a provider.

        Args:
            provider: Provider name
            entity_type: Local entity type
            check_enabled: If True, also check that sync is enabled

        Returns:
            True if entity is configured for sync with this provider
        """
        config = self._providers.get(provider)
        if config is None:
            return False

        if check_enabled and not config.enabled:
            return False

        entity_config = config.entities.get(entity_type)
        if entity_config is None:
            return False

        return not (check_enabled and not entity_config.enabled)

    def get_providers_for_entity(self, entity_type: str) -> list[str]:
        """Get all providers that can sync a given entity type.

        Args:
            entity_type: Local entity type (e.g., "Task")

        Returns:
            List of provider names that have this entity configured
        """
        providers = []
        for name, config in self._providers.items():
            if config.enabled and entity_type in config.entities:
                entity_config = config.entities[entity_type]
                if entity_config.enabled:
                    providers.append(name)
        return providers

    def clear_adapter_cache(self, provider: str | None = None) -> None:
        """Clear cached adapter instances.

        Useful for testing or when adapters need to be recreated.

        Args:
            provider: If specified, only clear this provider's adapter.
                     If None, clear all adapters.
        """
        if provider is not None:
            self._adapters.pop(provider, None)
        else:
            self._adapters.clear()

    def register_from_capabilities(
        self,
        capabilities: dict[str, Any],  # dict[str, IntegrationCapability]
    ) -> None:
        """Auto-register entity configs from discovered IntegrationCapabilities.

        For each capability, creates EntitySyncConfig and adds it to
        matching providers that are already registered. This enables
        declarative model-level integration configuration.

        Models declare WHAT they sync with (via IntegrationCapability),
        and this method wires them to providers that have HOW to connect.

        Args:
            capabilities: Dict mapping entity name to IntegrationCapability

        Example:
            >>> # Model declares capability
            >>> class Task(BasePattern, IntegrationMixin):
            ...     class Pattern:
            ...         integration = IntegrationCapability(
            ...             providers=["linear"],
            ...             sync_mode=SyncMode.BIDIRECTIONAL,
            ...         )
            ...
            >>> # Registry already has provider registered
            >>> registry.register(
            ...     name="linear",
            ...     adapter_class=LinearAdapter,
            ...     config=LinearConfig(api_key="..."),
            ... )
            >>>
            >>> # Wire capabilities to providers
            >>> registry.register_from_capabilities({"Task": Task.Pattern.integration})
            >>>
            >>> # Entity config is now available
            >>> assert registry.is_entity_syncable("linear", "Task")
        """
        for entity_name, cap in capabilities.items():
            # Get provider list from capability
            providers = getattr(cap, "providers", [])

            for provider_name in providers:
                if provider_name not in self._providers:
                    continue

                provider_config = self._providers[provider_name]

                # Skip if entity already configured (explicit config wins)
                if entity_name in provider_config.entities:
                    continue

                # Get sync mode value (handle both enum and string)
                sync_mode = getattr(cap, "sync_mode", "bidirectional")
                if hasattr(sync_mode, "value"):
                    sync_mode = sync_mode.value

                # Create entity config from capability
                entity_config = EntitySyncConfig(
                    remote_entity=getattr(cap, "remote_entity", None) or entity_name,
                    sync_mode=sync_mode,
                    conflict_resolution=getattr(
                        cap, "conflict_resolution", "newest_wins"
                    ),
                    state_field=getattr(cap, "state_field", "status") or "status",
                )
                provider_config.entities[entity_name] = entity_config

    # =========================================================================
    # Connection-Centric API (Phase 4a+)
    # =========================================================================

    def register_connection(
        self,
        connection: Connection,
        adapter_class: type[IntegrationAdapter[Any]],
    ) -> None:
        """Register a connection with its adapter class.

        Registers a Connection (typically loaded from database) with the
        registry, associating it with the adapter class to use. The adapter
        is instantiated lazily when first requested via get_adapter_for_connection().

        Note: The connection's config_encrypted field contains the encrypted
        adapter configuration. It will be decrypted when creating the adapter.

        Args:
            connection: The Connection instance (from database)
            adapter_class: The adapter class to use for this connection

        Raises:
            ValueError: If a connection with this ID is already registered
            ValueError: If webhook_path is already in use

        Example:
            >>> from pattern_stack.atoms.integrations.models import Connection
            >>>
            >>> # Load connection from database
            >>> connection = await db.get(Connection, connection_id)
            >>>
            >>> # Register with adapter class
            >>> registry.register_connection(connection, LinearAdapter)
            >>>
            >>> # Later, get adapter for this connection
            >>> adapter = registry.get_adapter_for_connection(connection.id)
        """
        if connection.id in self._connections:
            raise ValueError(f"Connection {connection.id} is already registered")

        if connection.webhook_path in self._webhook_path_index:
            existing_id = self._webhook_path_index[connection.webhook_path]
            raise ValueError(
                f"webhook_path {connection.webhook_path!r} is already in use "
                f"by connection {existing_id}"
            )

        self._connections[connection.id] = connection
        self._adapter_classes[connection.id] = adapter_class
        self._webhook_path_index[connection.webhook_path] = connection.id

    def unregister_connection(self, connection_id: UUID) -> bool:
        """Unregister a connection from the registry.

        Also removes any cached adapter instance and webhook path index entry.

        Args:
            connection_id: The connection ID to unregister

        Returns:
            True if connection was removed, False if not found
        """
        if connection_id not in self._connections:
            return False

        connection = self._connections[connection_id]
        self._webhook_path_index.pop(connection.webhook_path, None)
        self._connection_adapters.pop(connection_id, None)
        self._adapter_classes.pop(connection_id, None)
        del self._connections[connection_id]
        return True

    def get_adapter_for_connection(
        self,
        connection_id: UUID,
        encryption_key: bytes,
    ) -> IntegrationAdapter[Any]:
        """Get an adapter instance for a connection.

        Adapters are lazily instantiated from their class + decrypted config
        on first access. Subsequent calls return the same instance.

        Args:
            connection_id: The connection's UUID
            encryption_key: Key to decrypt the connection's config

        Returns:
            The adapter instance with typed config

        Raises:
            KeyError: If connection is not registered
            RuntimeError: If connection is disabled
            ConfigEncryptionError: If config decryption fails

        Example:
            >>> adapter = registry.get_adapter_for_connection(
            ...     connection_id=conn.id,
            ...     encryption_key=settings.encryption_key,
            ... )
            >>> external_id = await adapter.push(entity_type, entity_id, data)
        """
        from pattern_stack.atoms.integrations.encryption import decrypt_config

        if connection_id not in self._connections:
            raise KeyError(f"Connection {connection_id} is not registered")

        connection = self._connections[connection_id]
        if not connection.enabled:
            raise RuntimeError(f"Connection {connection_id} is disabled")

        # Lazy instantiation from class + decrypted config
        if connection_id not in self._connection_adapters:
            adapter_class = self._adapter_classes[connection_id]
            config_dict = decrypt_config(connection.config_encrypted, encryption_key)

            # Create config instance from dict
            config_class = adapter_class.config_class
            config = config_class(**config_dict)

            self._connection_adapters[connection_id] = adapter_class(config)

        adapter: IntegrationAdapter[Any] = self._connection_adapters[connection_id]
        return adapter

    def get_connection(self, connection_id: UUID) -> Connection | None:
        """Get a connection by its ID.

        Args:
            connection_id: The connection's UUID

        Returns:
            Connection if found, None otherwise
        """
        return self._connections.get(connection_id)

    def get_connection_by_webhook_path(self, webhook_path: str) -> Connection | None:
        """Look up a connection by its webhook path.

        Used by the webhook router to identify which connection a webhook
        is destined for based on the URL path.

        Args:
            webhook_path: The webhook path slug (e.g., "eng_linear")

        Returns:
            Connection if found, None otherwise

        Example:
            >>> # Webhook received at /webhooks/connections/eng_linear
            >>> connection = registry.get_connection_by_webhook_path("eng_linear")
            >>> if connection:
            ...     adapter = registry.get_adapter_for_connection(connection.id)
        """
        connection_id = self._webhook_path_index.get(webhook_path)
        if connection_id is None:
            return None
        return self._connections.get(connection_id)

    def list_connections(
        self,
        *,
        provider_type: str | None = None,
        include_disabled: bool = False,
    ) -> list[Connection]:
        """List all registered connections.

        Args:
            provider_type: If specified, only return connections of this type
            include_disabled: If True, include disabled connections

        Returns:
            List of Connection instances
        """
        connections = []
        for connection in self._connections.values():
            if not include_disabled and not connection.enabled:
                continue
            if provider_type is not None and connection.provider_type != provider_type:
                continue
            connections.append(connection)
        return connections

    def clear_connection_adapter_cache(
        self,
        connection_id: UUID | None = None,
    ) -> None:
        """Clear cached connection adapter instances.

        Useful for testing or when adapters need to be recreated
        (e.g., after config rotation).

        Args:
            connection_id: If specified, only clear this connection's adapter.
                          If None, clear all connection adapters.
        """
        if connection_id is not None:
            self._connection_adapters.pop(connection_id, None)
        else:
            self._connection_adapters.clear()
