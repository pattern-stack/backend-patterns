"""Integration registry for managing provider adapters.

Provides the IntegrationRegistry class which manages provider configurations
and adapter instances. Adapters are lazily instantiated via their factories
when first requested.

Example:
    >>> from pattern_stack.atoms.integrations import (
    ...     get_integration_registry,
    ...     configure_integrations,
    ... )
    >>>
    >>> # Get the singleton registry
    >>> registry = get_integration_registry()
    >>>
    >>> # List providers
    >>> providers = registry.list_providers()
    >>>
    >>> # Get an adapter (lazy instantiation)
    >>> adapter = registry.get_adapter("jira")
    >>>
    >>> # Check if entity is syncable
    >>> if registry.is_entity_syncable("jira", "Task"):
    ...     config = registry.get_entity_config("jira", "Task")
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
    from collections.abc import Callable


class IntegrationRegistry:
    """Registry for managing integration providers and adapters.

    The registry holds provider configurations and manages the lifecycle
    of adapter instances. Adapters are lazily instantiated when first
    requested via get_adapter().

    Thread Safety:
        The registry is not thread-safe. In async contexts, this is typically
        fine as long as configuration happens at startup before concurrent
        access begins.

    Example:
        >>> registry = IntegrationRegistry()
        >>>
        >>> # Register a provider
        >>> registry.register(
        ...     name="jira",
        ...     adapter_factory=lambda: JiraAdapter(),
        ...     webhook_secret="secret",
        ...     entities={"Task": EntitySyncConfig(remote_entity="issue")},
        ... )
        >>>
        >>> # Get adapter (creates instance on first call)
        >>> adapter = registry.get_adapter("jira")
        >>>
        >>> # Check entity configuration
        >>> if registry.is_entity_syncable("jira", "Task"):
        ...     config = registry.get_entity_config("jira", "Task")
    """

    def __init__(self, config: IntegrationConfig | None = None) -> None:
        """Initialize the registry.

        Args:
            config: Optional initial configuration with providers
        """
        self._providers: dict[str, ProviderConfig] = {}
        self._adapters: dict[str, Any] = {}  # Lazy-loaded adapter instances
        self._default_retry_config = RetryConfig()

        if config:
            self._default_retry_config = config.default_retry_config
            for provider in config.providers:
                self._providers[provider.name] = provider

    def register(
        self,
        name: str,
        adapter_factory: Callable[[], Any],
        *,
        webhook_secret: str | None = None,
        entities: dict[str, EntitySyncConfig] | None = None,
        retry_config: RetryConfig | None = None,
        enabled: bool = True,
    ) -> None:
        """Register a provider with the registry.

        Args:
            name: Unique provider name (e.g., "jira", "salesforce")
            adapter_factory: Callable that creates an adapter instance
            webhook_secret: Secret for webhook signature validation
            entities: Dict mapping entity types to sync configuration
            retry_config: Retry behavior for this provider
            enabled: Whether this provider is enabled

        Raises:
            ValueError: If a provider with this name is already registered

        Example:
            >>> registry.register(
            ...     name="jira",
            ...     adapter_factory=lambda: JiraAdapter(api_key="..."),
            ...     webhook_secret="whsec_...",
            ...     entities={"Task": EntitySyncConfig(remote_entity="issue")},
            ... )
        """
        if name in self._providers:
            raise ValueError(f"Provider {name!r} is already registered")

        provider = ProviderConfig(
            name=name,
            adapter_factory=adapter_factory,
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

    def get_adapter(self, provider: str) -> Any:
        """Get an adapter instance for a provider.

        Adapters are lazily instantiated via their factory on first access.
        Subsequent calls return the same instance.

        Args:
            provider: Provider name

        Returns:
            The adapter instance

        Raises:
            KeyError: If provider is not registered
            RuntimeError: If provider is disabled
        """
        if provider not in self._providers:
            raise KeyError(f"Provider {provider!r} is not registered")

        config = self._providers[provider]
        if not config.enabled:
            raise RuntimeError(f"Provider {provider!r} is disabled")

        # Lazy instantiation
        if provider not in self._adapters:
            self._adapters[provider] = config.adapter_factory()

        return self._adapters[provider]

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

        return [
            name for name, config in self._providers.items() if config.enabled
        ]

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
