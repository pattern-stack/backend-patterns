"""Tests for IntegrationRegistry and singleton functions."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

import pytest

from pattern_stack.atoms.integrations import (
    configure_integrations,
    get_integration_registry,
    reset_integrations,
)
from pattern_stack.atoms.integrations.adapter import DiscoveredState, IntegrationAdapter
from pattern_stack.atoms.integrations.config import (
    EntitySyncConfig,
    IntegrationConfig,
    ProviderConfig,
    RetryConfig,
)
from pattern_stack.atoms.integrations.registry import IntegrationRegistry


# Test adapter with typed config
@dataclass(frozen=True)
class MockAdapterConfig:
    """Test config for MockAdapter."""

    api_key: str
    name: str = "mock"
    base_url: str = "https://mock.test"


class MockAdapter(IntegrationAdapter[MockAdapterConfig]):
    """Test adapter implementation."""

    config_class = MockAdapterConfig

    async def push(
        self, entity_type: str, entity_id: UUID, data: dict[str, Any]
    ) -> str:
        return f"mock-{entity_id}"

    async def pull(self, external_id: str) -> dict[str, Any]:
        return {"id": external_id}

    async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
        return [DiscoveredState(remote_id="1", remote_name="Open")]

    def extract_webhook_id(self, payload: dict[str, Any]) -> str:
        """Extract webhook ID from mock payload."""
        return payload.get("webhook_id", "mock_webhook_id")

    @property
    def provider_name(self) -> str:
        """Override to use config name."""
        return self.config.name


@pytest.fixture
def sample_entity_config():
    """Create a sample entity sync config."""
    return EntitySyncConfig(
        remote_entity="issue",
        sync_mode="bidirectional",
        conflict_resolution="newest_wins",
    )


@pytest.fixture
def sample_provider_config(sample_entity_config):
    """Create a sample provider config."""
    return ProviderConfig(
        name="jira",
        adapter_class=MockAdapter,
        config=MockAdapterConfig(api_key="test-key", name="jira"),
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

    def test_register_provider(self, sample_entity_config) -> None:
        """Test registering a provider."""
        registry = IntegrationRegistry()

        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test-key", name="jira"),
            webhook_secret="secret",
            entities={"Task": sample_entity_config},
        )

        assert "jira" in registry.list_providers()

    def test_register_duplicate_raises(self) -> None:
        """Test that registering duplicate provider raises error."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )

        with pytest.raises(ValueError, match="already registered"):
            registry.register(
                name="jira",
                adapter_class=MockAdapter,
                config=MockAdapterConfig(api_key="test"),
            )

    def test_unregister_provider(self) -> None:
        """Test unregistering a provider."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )

        result = registry.unregister("jira")

        assert result is True
        assert "jira" not in registry.list_providers()

    def test_unregister_nonexistent(self) -> None:
        """Test unregistering non-existent provider returns False."""
        registry = IntegrationRegistry()

        result = registry.unregister("jira")
        assert result is False

    def test_unregister_clears_adapter_cache(self) -> None:
        """Test that unregister clears cached adapter."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test", name="jira"),
        )

        # Get adapter to cache it
        adapter = registry.get_adapter("jira")
        assert adapter is not None
        assert adapter.config.name == "jira"

        # Unregister
        registry.unregister("jira")

        # Re-register and get adapter - should be new instance with new config
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="new-key", name="new"),
        )
        new_adapter = registry.get_adapter("jira")
        assert new_adapter.config.name == "new"

    def test_get_adapter_lazy_instantiation(self) -> None:
        """Test that adapters are lazily instantiated."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )

        # Check internal state - no adapter cached yet
        assert "jira" not in registry._adapters

        # First access creates adapter
        adapter1 = registry.get_adapter("jira")
        assert adapter1 is not None
        assert "jira" in registry._adapters

        # Second access returns cached instance
        adapter2 = registry.get_adapter("jira")
        assert adapter2 is adapter1

    def test_get_adapter_not_registered(self) -> None:
        """Test that getting unregistered adapter raises KeyError."""
        registry = IntegrationRegistry()

        with pytest.raises(KeyError, match="not registered"):
            registry.get_adapter("jira")

    def test_get_adapter_disabled(self) -> None:
        """Test that getting disabled adapter raises RuntimeError."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            enabled=False,
        )

        with pytest.raises(RuntimeError, match="disabled"):
            registry.get_adapter("jira")

    def test_get_adapter_has_typed_config(self) -> None:
        """Test that adapter instance has typed config."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(
                api_key="secret-key", base_url="https://jira.test"
            ),
        )

        adapter = registry.get_adapter("jira")

        # Config is properly typed
        assert adapter.config.api_key == "secret-key"
        assert adapter.config.base_url == "https://jira.test"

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

    def test_get_retry_config_default(self) -> None:
        """Test getting default retry config when provider has none."""
        provider = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            retry_config=None,  # No provider-specific config
        )
        default_retry = RetryConfig(max_attempts=10)
        config = IntegrationConfig(
            providers=[provider], default_retry_config=default_retry
        )
        registry = IntegrationRegistry(config)

        result = registry.get_retry_config("jira")

        assert result.max_attempts == 10  # Default

    def test_list_providers_excludes_disabled(self) -> None:
        """Test that list_providers excludes disabled by default."""
        enabled = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            enabled=True,
        )
        disabled = ProviderConfig(
            name="salesforce",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            enabled=False,
        )
        config = IntegrationConfig(providers=[enabled, disabled])
        registry = IntegrationRegistry(config)

        result = registry.list_providers()

        assert result == ["jira"]

    def test_list_providers_includes_disabled(self) -> None:
        """Test that list_providers can include disabled."""
        enabled = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            enabled=True,
        )
        disabled = ProviderConfig(
            name="salesforce",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            enabled=False,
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

    def test_is_entity_syncable_disabled_provider(self) -> None:
        """Test is_entity_syncable returns False for disabled provider."""
        provider = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            entities={"Task": EntitySyncConfig(remote_entity="issue")},
            enabled=False,
        )
        config = IntegrationConfig(providers=[provider])
        registry = IntegrationRegistry(config)

        assert registry.is_entity_syncable("jira", "Task") is False

    def test_is_entity_syncable_disabled_entity(self) -> None:
        """Test is_entity_syncable returns False for disabled entity."""
        provider = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            entities={
                "Task": EntitySyncConfig(remote_entity="issue", enabled=False),
            },
        )
        config = IntegrationConfig(providers=[provider])
        registry = IntegrationRegistry(config)

        assert registry.is_entity_syncable("jira", "Task") is False

    def test_is_entity_syncable_skip_enabled_check(self) -> None:
        """Test is_entity_syncable with check_enabled=False."""
        provider = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            entities={"Task": EntitySyncConfig(remote_entity="issue")},
            enabled=False,
        )
        config = IntegrationConfig(providers=[provider])
        registry = IntegrationRegistry(config)

        assert registry.is_entity_syncable("jira", "Task", check_enabled=False) is True

    def test_get_providers_for_entity(self) -> None:
        """Test getting all providers for an entity type."""
        jira = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            entities={"Task": EntitySyncConfig(remote_entity="issue")},
        )
        salesforce = ProviderConfig(
            name="salesforce",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            entities={"Task": EntitySyncConfig(remote_entity="task")},
        )
        config = IntegrationConfig(providers=[jira, salesforce])
        registry = IntegrationRegistry(config)

        result = registry.get_providers_for_entity("Task")

        assert set(result) == {"jira", "salesforce"}

    def test_get_providers_for_entity_excludes_disabled(self) -> None:
        """Test get_providers_for_entity excludes disabled."""
        enabled = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            entities={"Task": EntitySyncConfig(remote_entity="issue")},
            enabled=True,
        )
        disabled = ProviderConfig(
            name="salesforce",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            entities={"Task": EntitySyncConfig(remote_entity="task")},
            enabled=False,
        )
        config = IntegrationConfig(providers=[enabled, disabled])
        registry = IntegrationRegistry(config)

        result = registry.get_providers_for_entity("Task")

        assert result == ["jira"]

    def test_clear_adapter_cache_specific(self) -> None:
        """Test clearing specific adapter from cache."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test", name="jira"),
        )
        registry.register(
            name="salesforce",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test", name="salesforce"),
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

    def test_clear_adapter_cache_all(self) -> None:
        """Test clearing all adapters from cache."""
        registry = IntegrationRegistry()
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test", name="jira"),
        )
        registry.register(
            name="salesforce",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test", name="salesforce"),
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

    def test_register_from_capabilities(self) -> None:
        """Test register_from_capabilities adds entity configs from capabilities."""
        from pattern_stack.atoms.capabilities import SyncCapability
        from pattern_stack.atoms.integrations.protocols import TaskProtocol

        registry = IntegrationRegistry()
        registry.register(
            name="linear",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )

        # Create a capability with protocol binding
        cap = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
        )

        # Register from capabilities
        registry.register_from_capabilities({"Task": cap})

        # Entity should now be configured
        assert registry.is_entity_syncable("linear", "Task")
        entity_config = registry.get_entity_config("linear", "Task")
        assert entity_config is not None
        assert entity_config.remote_entity == "Task"
        assert entity_config.sync_mode == "bidirectional"

    def test_register_from_capabilities_skips_existing(self) -> None:
        """Test that explicit entity config takes precedence."""
        from pattern_stack.atoms.capabilities import SyncCapability
        from pattern_stack.atoms.integrations.protocols import TaskProtocol

        registry = IntegrationRegistry()
        registry.register(
            name="linear",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            # Explicit entity config
            entities={"Task": EntitySyncConfig(remote_entity="Issue")},
        )

        # Capability with different remote_entity would not override explicit config
        cap = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
        )

        # Register from capabilities
        registry.register_from_capabilities({"Task": cap})

        # Should keep original explicit config
        entity_config = registry.get_entity_config("linear", "Task")
        assert entity_config is not None
        assert entity_config.remote_entity == "Issue"  # Original, not capability's

    def test_register_from_capabilities_multiple_providers(self) -> None:
        """Test capability with multiple providers."""
        from pattern_stack.atoms.capabilities import SyncCapability
        from pattern_stack.atoms.integrations.protocols import TaskProtocol

        registry = IntegrationRegistry()
        registry.register(
            name="linear",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )
        registry.register(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )

        # Capability for both providers via protocol binding
        cap = SyncCapability(
            bindings={TaskProtocol: ["linear", "jira"]},
        )

        registry.register_from_capabilities({"Task": cap})

        # Both providers should have Task configured
        assert registry.is_entity_syncable("linear", "Task")
        assert registry.is_entity_syncable("jira", "Task")

        linear_config = registry.get_entity_config("linear", "Task")
        jira_config = registry.get_entity_config("jira", "Task")
        # Default sync mode is bidirectional
        assert linear_config.sync_mode == "bidirectional"
        assert jira_config.sync_mode == "bidirectional"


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

    def test_configure_integrations_with_config(self) -> None:
        """Test configure_integrations with config."""
        provider = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )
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

    def test_reset_integrations_clears_singleton(self) -> None:
        """Test that reset_integrations clears the singleton."""
        provider = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )
        configure_integrations(IntegrationConfig(providers=[provider]))

        registry1 = get_integration_registry()
        assert "jira" in registry1.list_providers()

        reset_integrations()

        registry2 = get_integration_registry()
        assert registry1 is not registry2
        assert registry2.list_providers() == []


class TestConnectionCentricRegistry:
    """Tests for connection-centric registry API (Phase 4a+)."""

    @pytest.fixture
    def encryption_key(self):
        """Generate encryption key for tests."""
        from pattern_stack.atoms.integrations.encryption import generate_key

        return generate_key()

    @pytest.fixture
    def mock_connection(self, encryption_key):
        """Create a mock Connection object."""
        from dataclasses import asdict
        from uuid import uuid4

        from pattern_stack.atoms.integrations.encryption import encrypt_config
        from pattern_stack.atoms.integrations.models import Connection

        config_dict = asdict(MockAdapterConfig(api_key="test_key", name="mock"))
        encrypted = encrypt_config(config_dict, encryption_key)

        # Create a mock connection (not persisted to DB)
        conn = Connection(
            provider_type="mock",
            name="Test Mock Connection",
            webhook_path="test_mock_webhook",
            config_encrypted=encrypted,
            enabled=True,
        )
        # Manually set ID since not persisted
        object.__setattr__(conn, "id", uuid4())
        return conn

    def test_register_connection(self, mock_connection):
        """Can register a connection with adapter class."""
        registry = IntegrationRegistry()

        registry.register_connection(mock_connection, MockAdapter)

        assert registry.get_connection(mock_connection.id) is not None

    def test_register_connection_duplicate_raises(self, mock_connection):
        """Registering same connection twice raises ValueError."""
        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        with pytest.raises(ValueError, match="already registered"):
            registry.register_connection(mock_connection, MockAdapter)

    def test_register_connection_duplicate_webhook_path_raises(
        self, mock_connection, encryption_key
    ):
        """Registering connection with duplicate webhook_path raises ValueError."""
        from uuid import uuid4

        from pattern_stack.atoms.integrations.encryption import encrypt_config
        from pattern_stack.atoms.integrations.models import Connection

        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        # Create another connection with same webhook_path
        conn2 = Connection(
            provider_type="mock",
            name="Another Connection",
            webhook_path=mock_connection.webhook_path,  # Duplicate!
            config_encrypted=encrypt_config({"api_key": "x"}, encryption_key),
            enabled=True,
        )
        object.__setattr__(conn2, "id", uuid4())

        with pytest.raises(ValueError, match="webhook_path.*already in use"):
            registry.register_connection(conn2, MockAdapter)

    def test_unregister_connection(self, mock_connection):
        """Can unregister a connection."""
        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        result = registry.unregister_connection(mock_connection.id)

        assert result is True
        assert registry.get_connection(mock_connection.id) is None

    def test_unregister_nonexistent_connection(self):
        """Unregistering nonexistent connection returns False."""
        from uuid import uuid4

        registry = IntegrationRegistry()

        result = registry.unregister_connection(uuid4())
        assert result is False

    def test_get_adapter_for_connection(self, mock_connection, encryption_key):
        """Can get adapter for a registered connection."""
        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        adapter = registry.get_adapter_for_connection(
            mock_connection.id, encryption_key
        )

        assert adapter is not None
        assert isinstance(adapter, MockAdapter)
        assert adapter.config.api_key == "test_key"

    def test_get_adapter_for_connection_lazy_instantiation(
        self, mock_connection, encryption_key
    ):
        """Adapter is lazily instantiated and cached."""
        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        # First call creates adapter
        adapter1 = registry.get_adapter_for_connection(
            mock_connection.id, encryption_key
        )
        # Second call returns cached instance
        adapter2 = registry.get_adapter_for_connection(
            mock_connection.id, encryption_key
        )

        assert adapter1 is adapter2

    def test_get_adapter_for_connection_not_registered(self, encryption_key):
        """Getting adapter for unregistered connection raises KeyError."""
        from uuid import uuid4

        registry = IntegrationRegistry()

        with pytest.raises(KeyError, match="not registered"):
            registry.get_adapter_for_connection(uuid4(), encryption_key)

    def test_get_adapter_for_connection_disabled(self, mock_connection, encryption_key):
        """Getting adapter for disabled connection raises RuntimeError."""
        # Disable the connection
        object.__setattr__(mock_connection, "enabled", False)

        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        with pytest.raises(RuntimeError, match="disabled"):
            registry.get_adapter_for_connection(mock_connection.id, encryption_key)

    def test_get_connection_by_webhook_path(self, mock_connection):
        """Can look up connection by webhook path."""
        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        conn = registry.get_connection_by_webhook_path(mock_connection.webhook_path)

        assert conn is not None
        assert conn.id == mock_connection.id

    def test_get_connection_by_webhook_path_not_found(self):
        """Looking up nonexistent webhook path returns None."""
        registry = IntegrationRegistry()

        conn = registry.get_connection_by_webhook_path("nonexistent")
        assert conn is None

    def test_list_connections_empty(self):
        """Empty registry returns empty list."""
        registry = IntegrationRegistry()

        assert registry.list_connections() == []

    def test_list_connections(self, mock_connection, encryption_key):
        """Can list all registered connections."""
        from uuid import uuid4

        from pattern_stack.atoms.integrations.encryption import encrypt_config
        from pattern_stack.atoms.integrations.models import Connection

        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        # Add another connection
        conn2 = Connection(
            provider_type="jira",
            name="Jira Connection",
            webhook_path="jira_webhook",
            config_encrypted=encrypt_config({"api_key": "x"}, encryption_key),
            enabled=True,
        )
        object.__setattr__(conn2, "id", uuid4())
        registry.register_connection(conn2, MockAdapter)

        connections = registry.list_connections()

        assert len(connections) == 2

    def test_list_connections_by_provider_type(self, mock_connection, encryption_key):
        """Can filter connections by provider type."""
        from uuid import uuid4

        from pattern_stack.atoms.integrations.encryption import encrypt_config
        from pattern_stack.atoms.integrations.models import Connection

        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        # Add connection of different type
        jira_conn = Connection(
            provider_type="jira",
            name="Jira Connection",
            webhook_path="jira_webhook",
            config_encrypted=encrypt_config({"api_key": "x"}, encryption_key),
            enabled=True,
        )
        object.__setattr__(jira_conn, "id", uuid4())
        registry.register_connection(jira_conn, MockAdapter)

        mock_connections = registry.list_connections(provider_type="mock")

        assert len(mock_connections) == 1
        assert mock_connections[0].id == mock_connection.id

    def test_list_connections_excludes_disabled(self, mock_connection, encryption_key):
        """Disabled connections are excluded by default."""
        from uuid import uuid4

        from pattern_stack.atoms.integrations.encryption import encrypt_config
        from pattern_stack.atoms.integrations.models import Connection

        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        # Add disabled connection
        disabled_conn = Connection(
            provider_type="disabled",
            name="Disabled Connection",
            webhook_path="disabled_webhook",
            config_encrypted=encrypt_config({"api_key": "x"}, encryption_key),
            enabled=False,
        )
        object.__setattr__(disabled_conn, "id", uuid4())
        registry.register_connection(disabled_conn, MockAdapter)

        connections = registry.list_connections()

        assert len(connections) == 1
        assert connections[0].id == mock_connection.id

    def test_list_connections_includes_disabled(self, mock_connection, encryption_key):
        """Can include disabled connections in list."""
        from uuid import uuid4

        from pattern_stack.atoms.integrations.encryption import encrypt_config
        from pattern_stack.atoms.integrations.models import Connection

        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        # Add disabled connection
        disabled_conn = Connection(
            provider_type="disabled",
            name="Disabled Connection",
            webhook_path="disabled_webhook",
            config_encrypted=encrypt_config({"api_key": "x"}, encryption_key),
            enabled=False,
        )
        object.__setattr__(disabled_conn, "id", uuid4())
        registry.register_connection(disabled_conn, MockAdapter)

        connections = registry.list_connections(include_disabled=True)

        assert len(connections) == 2

    def test_clear_connection_adapter_cache_specific(
        self, mock_connection, encryption_key
    ):
        """Can clear specific connection's adapter cache."""
        from uuid import uuid4

        from pattern_stack.atoms.integrations.encryption import encrypt_config
        from pattern_stack.atoms.integrations.models import Connection

        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        conn2 = Connection(
            provider_type="other",
            name="Other Connection",
            webhook_path="other_webhook",
            config_encrypted=encrypt_config(
                {"api_key": "x", "name": "o"}, encryption_key
            ),
            enabled=True,
        )
        object.__setattr__(conn2, "id", uuid4())
        registry.register_connection(conn2, MockAdapter)

        # Get adapters to cache them
        adapter1 = registry.get_adapter_for_connection(
            mock_connection.id, encryption_key
        )
        adapter2 = registry.get_adapter_for_connection(conn2.id, encryption_key)

        # Clear only first connection's cache
        registry.clear_connection_adapter_cache(mock_connection.id)

        # First adapter should be new instance
        new_adapter1 = registry.get_adapter_for_connection(
            mock_connection.id, encryption_key
        )
        assert new_adapter1 is not adapter1

        # Second adapter should be same instance
        same_adapter2 = registry.get_adapter_for_connection(conn2.id, encryption_key)
        assert same_adapter2 is adapter2

    def test_clear_connection_adapter_cache_all(self, mock_connection, encryption_key):
        """Can clear all connection adapter caches."""
        from uuid import uuid4

        from pattern_stack.atoms.integrations.encryption import encrypt_config
        from pattern_stack.atoms.integrations.models import Connection

        registry = IntegrationRegistry()
        registry.register_connection(mock_connection, MockAdapter)

        conn2 = Connection(
            provider_type="other",
            name="Other Connection",
            webhook_path="other_webhook",
            config_encrypted=encrypt_config(
                {"api_key": "x", "name": "o"}, encryption_key
            ),
            enabled=True,
        )
        object.__setattr__(conn2, "id", uuid4())
        registry.register_connection(conn2, MockAdapter)

        # Get adapters to cache them
        adapter1 = registry.get_adapter_for_connection(
            mock_connection.id, encryption_key
        )
        adapter2 = registry.get_adapter_for_connection(conn2.id, encryption_key)

        # Clear all caches
        registry.clear_connection_adapter_cache()

        # Both adapters should be new instances
        new_adapter1 = registry.get_adapter_for_connection(
            mock_connection.id, encryption_key
        )
        new_adapter2 = registry.get_adapter_for_connection(conn2.id, encryption_key)

        assert new_adapter1 is not adapter1
        assert new_adapter2 is not adapter2
