"""Tests for IntegrationRegistry and singleton functions."""

import pytest

from pattern_stack.atoms.integrations import (
    configure_integrations,
    get_integration_registry,
    reset_integrations,
)
from pattern_stack.atoms.integrations.config import (
    EntitySyncConfig,
    IntegrationConfig,
    ProviderConfig,
    RetryConfig,
)
from pattern_stack.atoms.integrations.registry import IntegrationRegistry


@pytest.fixture
def mock_adapter():
    """Create a mock adapter for testing."""

    class MockAdapter:
        def __init__(self, name: str = "mock"):
            self.name = name
            self.provider_name = name

    return MockAdapter


@pytest.fixture
def sample_entity_config():
    """Create a sample entity sync config."""
    return EntitySyncConfig(
        remote_entity="issue",
        sync_mode="bidirectional",
        conflict_resolution="newest_wins",
    )


@pytest.fixture
def sample_provider_config(mock_adapter, sample_entity_config):
    """Create a sample provider config."""
    return ProviderConfig(
        name="jira",
        adapter_factory=lambda: mock_adapter("jira"),
        webhook_secret="secret123",
        entities={"Task": sample_entity_config},
        retry_config=RetryConfig(max_attempts=5),
    )


class TestIntegrationRegistry:
    """Tests for IntegrationRegistry class."""

    def test_empty_registry(self) -> None:
        """Test creating an empty registry."""
        registry = IntegrationRegistry()

        assert registry.list_providers() == []

    def test_registry_with_config(self, sample_provider_config) -> None:
        """Test creating registry with initial config."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        assert registry.list_providers() == ["jira"]

    def test_register_provider(self, mock_adapter, sample_entity_config) -> None:
        """Test registering a provider."""
        registry = IntegrationRegistry()

        registry.register(
            name="jira",
            adapter_factory=lambda: mock_adapter("jira"),
            webhook_secret="secret",
            entities={"Task": sample_entity_config},
        )

        assert "jira" in registry.list_providers()

    def test_register_duplicate_raises(self, mock_adapter) -> None:
        """Test that registering duplicate provider raises error."""
        registry = IntegrationRegistry()
        registry.register(name="jira", adapter_factory=lambda: mock_adapter())

        with pytest.raises(ValueError, match="already registered"):
            registry.register(name="jira", adapter_factory=lambda: mock_adapter())

    def test_unregister_provider(self, mock_adapter) -> None:
        """Test unregistering a provider."""
        registry = IntegrationRegistry()
        registry.register(name="jira", adapter_factory=lambda: mock_adapter())

        result = registry.unregister("jira")

        assert result is True
        assert "jira" not in registry.list_providers()

    def test_unregister_nonexistent(self) -> None:
        """Test unregistering non-existent provider returns False."""
        registry = IntegrationRegistry()

        result = registry.unregister("jira")
        assert result is False

    def test_unregister_clears_adapter_cache(self, mock_adapter) -> None:
        """Test that unregister clears cached adapter."""
        registry = IntegrationRegistry()
        registry.register(name="jira", adapter_factory=lambda: mock_adapter())

        # Get adapter to cache it
        adapter = registry.get_adapter("jira")
        assert adapter is not None

        # Unregister
        registry.unregister("jira")

        # Re-register and get adapter - should be new instance
        registry.register(name="jira", adapter_factory=lambda: mock_adapter("new"))
        new_adapter = registry.get_adapter("jira")
        assert new_adapter.name == "new"

    def test_get_adapter_lazy_instantiation(self, mock_adapter) -> None:
        """Test that adapters are lazily instantiated."""
        call_count = 0

        def factory():
            nonlocal call_count
            call_count += 1
            return mock_adapter()

        registry = IntegrationRegistry()
        registry.register(name="jira", adapter_factory=factory)

        # Factory not called yet
        assert call_count == 0

        # First access calls factory
        registry.get_adapter("jira")
        assert call_count == 1

        # Second access returns cached instance
        registry.get_adapter("jira")
        assert call_count == 1

    def test_get_adapter_not_registered(self) -> None:
        """Test that getting unregistered adapter raises KeyError."""
        registry = IntegrationRegistry()

        with pytest.raises(KeyError, match="not registered"):
            registry.get_adapter("jira")

    def test_get_adapter_disabled(self, mock_adapter) -> None:
        """Test that getting disabled adapter raises RuntimeError."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira", adapter_factory=lambda: mock_adapter(), enabled=False
        )

        with pytest.raises(RuntimeError, match="disabled"):
            registry.get_adapter("jira")

    def test_get_provider_config(self, sample_provider_config) -> None:
        """Test getting provider configuration."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        result = registry.get_provider_config("jira")

        assert result is not None
        assert result.name == "jira"
        assert result.webhook_secret == "secret123"

    def test_get_provider_config_not_found(self) -> None:
        """Test getting non-existent provider config returns None."""
        registry = IntegrationRegistry()

        result = registry.get_provider_config("jira")
        assert result is None

    def test_get_entity_config(self, sample_provider_config) -> None:
        """Test getting entity configuration."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        result = registry.get_entity_config("jira", "Task")

        assert result is not None
        assert result.remote_entity == "issue"
        assert result.sync_mode == "bidirectional"

    def test_get_entity_config_not_found(self, sample_provider_config) -> None:
        """Test getting non-existent entity config returns None."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        # Unknown entity
        assert registry.get_entity_config("jira", "Unknown") is None
        # Unknown provider
        assert registry.get_entity_config("unknown", "Task") is None

    def test_get_webhook_secret(self, sample_provider_config) -> None:
        """Test getting webhook secret."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        result = registry.get_webhook_secret("jira")
        assert result == "secret123"

    def test_get_webhook_secret_not_found(self) -> None:
        """Test getting webhook secret for unknown provider returns None."""
        registry = IntegrationRegistry()

        result = registry.get_webhook_secret("jira")
        assert result is None

    def test_get_retry_config_provider_specific(self, sample_provider_config) -> None:
        """Test getting provider-specific retry config."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        result = registry.get_retry_config("jira")

        assert result.max_attempts == 5  # Provider-specific

    def test_get_retry_config_default(self, mock_adapter) -> None:
        """Test getting default retry config when provider has none."""
        provider = ProviderConfig(
            name="jira",
            adapter_factory=lambda: mock_adapter(),
            retry_config=None,  # No provider-specific config
        )
        default_retry = RetryConfig(max_attempts=10)
        config = IntegrationConfig(
            providers=[provider], default_retry_config=default_retry
        )
        registry = IntegrationRegistry(config)

        result = registry.get_retry_config("jira")

        assert result.max_attempts == 10  # Default

    def test_list_providers_excludes_disabled(self, mock_adapter) -> None:
        """Test that list_providers excludes disabled by default."""
        enabled = ProviderConfig(
            name="jira", adapter_factory=lambda: mock_adapter(), enabled=True
        )
        disabled = ProviderConfig(
            name="salesforce", adapter_factory=lambda: mock_adapter(), enabled=False
        )
        config = IntegrationConfig(providers=[enabled, disabled])
        registry = IntegrationRegistry(config)

        result = registry.list_providers()

        assert result == ["jira"]

    def test_list_providers_includes_disabled(self, mock_adapter) -> None:
        """Test that list_providers can include disabled."""
        enabled = ProviderConfig(
            name="jira", adapter_factory=lambda: mock_adapter(), enabled=True
        )
        disabled = ProviderConfig(
            name="salesforce", adapter_factory=lambda: mock_adapter(), enabled=False
        )
        config = IntegrationConfig(providers=[enabled, disabled])
        registry = IntegrationRegistry(config)

        result = registry.list_providers(include_disabled=True)

        assert set(result) == {"jira", "salesforce"}

    def test_list_entities(self, sample_provider_config) -> None:
        """Test listing entities for a provider."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        result = registry.list_entities("jira")

        assert result == ["Task"]

    def test_list_entities_unknown_provider(self) -> None:
        """Test listing entities for unknown provider returns empty."""
        registry = IntegrationRegistry()

        result = registry.list_entities("unknown")
        assert result == []

    def test_is_entity_syncable_true(self, sample_provider_config) -> None:
        """Test is_entity_syncable returns True for configured entity."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        assert registry.is_entity_syncable("jira", "Task") is True

    def test_is_entity_syncable_unknown_provider(self) -> None:
        """Test is_entity_syncable returns False for unknown provider."""
        registry = IntegrationRegistry()

        assert registry.is_entity_syncable("unknown", "Task") is False

    def test_is_entity_syncable_unknown_entity(self, sample_provider_config) -> None:
        """Test is_entity_syncable returns False for unknown entity."""
        config = IntegrationConfig(providers=[sample_provider_config])
        registry = IntegrationRegistry(config)

        assert registry.is_entity_syncable("jira", "Unknown") is False

    def test_is_entity_syncable_disabled_provider(self, mock_adapter) -> None:
        """Test is_entity_syncable returns False for disabled provider."""
        provider = ProviderConfig(
            name="jira",
            adapter_factory=lambda: mock_adapter(),
            entities={"Task": EntitySyncConfig(remote_entity="issue")},
            enabled=False,
        )
        config = IntegrationConfig(providers=[provider])
        registry = IntegrationRegistry(config)

        assert registry.is_entity_syncable("jira", "Task") is False

    def test_is_entity_syncable_disabled_entity(self, mock_adapter) -> None:
        """Test is_entity_syncable returns False for disabled entity."""
        provider = ProviderConfig(
            name="jira",
            adapter_factory=lambda: mock_adapter(),
            entities={
                "Task": EntitySyncConfig(remote_entity="issue", enabled=False),
            },
        )
        config = IntegrationConfig(providers=[provider])
        registry = IntegrationRegistry(config)

        assert registry.is_entity_syncable("jira", "Task") is False

    def test_is_entity_syncable_skip_enabled_check(self, mock_adapter) -> None:
        """Test is_entity_syncable with check_enabled=False."""
        provider = ProviderConfig(
            name="jira",
            adapter_factory=lambda: mock_adapter(),
            entities={"Task": EntitySyncConfig(remote_entity="issue")},
            enabled=False,
        )
        config = IntegrationConfig(providers=[provider])
        registry = IntegrationRegistry(config)

        assert registry.is_entity_syncable("jira", "Task", check_enabled=False) is True

    def test_get_providers_for_entity(self, mock_adapter) -> None:
        """Test getting all providers for an entity type."""
        jira = ProviderConfig(
            name="jira",
            adapter_factory=lambda: mock_adapter(),
            entities={"Task": EntitySyncConfig(remote_entity="issue")},
        )
        salesforce = ProviderConfig(
            name="salesforce",
            adapter_factory=lambda: mock_adapter(),
            entities={"Task": EntitySyncConfig(remote_entity="task")},
        )
        config = IntegrationConfig(providers=[jira, salesforce])
        registry = IntegrationRegistry(config)

        result = registry.get_providers_for_entity("Task")

        assert set(result) == {"jira", "salesforce"}

    def test_get_providers_for_entity_excludes_disabled(self, mock_adapter) -> None:
        """Test get_providers_for_entity excludes disabled."""
        enabled = ProviderConfig(
            name="jira",
            adapter_factory=lambda: mock_adapter(),
            entities={"Task": EntitySyncConfig(remote_entity="issue")},
            enabled=True,
        )
        disabled = ProviderConfig(
            name="salesforce",
            adapter_factory=lambda: mock_adapter(),
            entities={"Task": EntitySyncConfig(remote_entity="task")},
            enabled=False,
        )
        config = IntegrationConfig(providers=[enabled, disabled])
        registry = IntegrationRegistry(config)

        result = registry.get_providers_for_entity("Task")

        assert result == ["jira"]

    def test_clear_adapter_cache_specific(self, mock_adapter) -> None:
        """Test clearing specific adapter from cache."""
        registry = IntegrationRegistry()
        registry.register(name="jira", adapter_factory=lambda: mock_adapter("jira"))
        registry.register(
            name="salesforce", adapter_factory=lambda: mock_adapter("salesforce")
        )

        # Cache both adapters
        jira1 = registry.get_adapter("jira")
        sf1 = registry.get_adapter("salesforce")

        # Clear only jira
        registry.clear_adapter_cache("jira")

        # Jira should be new instance
        jira2 = registry.get_adapter("jira")
        assert jira2 is not jira1

        # Salesforce should be same instance
        sf2 = registry.get_adapter("salesforce")
        assert sf2 is sf1

    def test_clear_adapter_cache_all(self, mock_adapter) -> None:
        """Test clearing all adapters from cache."""
        registry = IntegrationRegistry()
        registry.register(name="jira", adapter_factory=lambda: mock_adapter("jira"))
        registry.register(
            name="salesforce", adapter_factory=lambda: mock_adapter("salesforce")
        )

        # Cache both adapters
        jira1 = registry.get_adapter("jira")
        sf1 = registry.get_adapter("salesforce")

        # Clear all
        registry.clear_adapter_cache()

        # Both should be new instances
        jira2 = registry.get_adapter("jira")
        sf2 = registry.get_adapter("salesforce")
        assert jira2 is not jira1
        assert sf2 is not sf1


class TestSingletonFunctions:
    """Tests for module-level singleton functions."""

    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        """Reset singleton before and after each test."""
        reset_integrations()
        yield
        reset_integrations()

    def test_configure_integrations_default(self) -> None:
        """Test configure_integrations with defaults."""
        configure_integrations()

        registry = get_integration_registry()
        assert registry.list_providers() == []

    def test_configure_integrations_with_config(self, mock_adapter) -> None:
        """Test configure_integrations with config."""
        provider = ProviderConfig(name="jira", adapter_factory=lambda: mock_adapter())
        config = IntegrationConfig(providers=[provider])

        configure_integrations(config)

        registry = get_integration_registry()
        assert registry.list_providers() == ["jira"]

    def test_get_integration_registry_auto_configure(self) -> None:
        """Test that get_integration_registry auto-configures if needed."""
        # Don't call configure_integrations first
        registry = get_integration_registry()

        assert registry is not None
        assert registry.list_providers() == []

    def test_get_integration_registry_returns_same_instance(self) -> None:
        """Test that get_integration_registry returns singleton."""
        registry1 = get_integration_registry()
        registry2 = get_integration_registry()

        assert registry1 is registry2

    def test_reset_integrations_clears_singleton(self, mock_adapter) -> None:
        """Test that reset_integrations clears the singleton."""
        provider = ProviderConfig(name="jira", adapter_factory=lambda: mock_adapter())
        configure_integrations(IntegrationConfig(providers=[provider]))

        registry1 = get_integration_registry()
        assert "jira" in registry1.list_providers()

        reset_integrations()

        registry2 = get_integration_registry()
        assert registry1 is not registry2
        assert registry2.list_providers() == []
