"""Tests for integration configuration dataclasses."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

import pytest

from pattern_stack.atoms.integrations.adapter import DiscoveredState, IntegrationAdapter
from pattern_stack.atoms.integrations.config import (
    EntitySyncConfig,
    IntegrationConfig,
    ProviderConfig,
    RetryConfig,
)


# Test adapter with typed config for tests
@dataclass(frozen=True)
class MockAdapterConfig:
    """Test config for MockAdapter."""

    api_key: str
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


class TestRetryConfig:
    """Tests for RetryConfig dataclass."""

    def test_default_values(self) -> None:
        """Test that RetryConfig has sensible defaults."""
        config = RetryConfig()

        assert config.max_attempts == 3
        assert config.backoff_multiplier == 2.0
        assert config.initial_delay_seconds == 1.0
        assert config.max_delay_seconds == 60.0
        assert 429 in config.retry_on_status_codes
        assert 500 in config.retry_on_status_codes

    def test_custom_values(self) -> None:
        """Test RetryConfig with custom values."""
        config = RetryConfig(
            max_attempts=5,
            backoff_multiplier=1.5,
            initial_delay_seconds=0.5,
            max_delay_seconds=30.0,
            retry_on_status_codes=(500, 502),
        )

        assert config.max_attempts == 5
        assert config.backoff_multiplier == 1.5
        assert config.initial_delay_seconds == 0.5
        assert config.max_delay_seconds == 30.0
        assert config.retry_on_status_codes == (500, 502)

    def test_get_delay_exponential_backoff(self) -> None:
        """Test that get_delay calculates exponential backoff correctly."""
        config = RetryConfig(
            initial_delay_seconds=1.0,
            backoff_multiplier=2.0,
            max_delay_seconds=60.0,
        )

        assert config.get_delay(0) == 1.0  # 1 * 2^0
        assert config.get_delay(1) == 2.0  # 1 * 2^1
        assert config.get_delay(2) == 4.0  # 1 * 2^2
        assert config.get_delay(3) == 8.0  # 1 * 2^3

    def test_get_delay_capped_at_max(self) -> None:
        """Test that get_delay is capped at max_delay_seconds."""
        config = RetryConfig(
            initial_delay_seconds=1.0,
            backoff_multiplier=2.0,
            max_delay_seconds=10.0,
        )

        # 1 * 2^5 = 32, but capped at 10
        assert config.get_delay(5) == 10.0
        # 1 * 2^10 = 1024, but capped at 10
        assert config.get_delay(10) == 10.0

    def test_frozen_dataclass(self) -> None:
        """Test that RetryConfig is immutable."""
        config = RetryConfig()

        with pytest.raises(AttributeError):
            config.max_attempts = 10  # type: ignore[misc]


class TestEntitySyncConfig:
    """Tests for EntitySyncConfig dataclass."""

    def test_minimal_config(self) -> None:
        """Test EntitySyncConfig with only required fields."""
        config = EntitySyncConfig(remote_entity="issue")

        assert config.remote_entity == "issue"
        assert config.sync_mode == "bidirectional"
        assert config.conflict_resolution == "newest_wins"
        assert config.field_mapping == {}
        assert config.state_field == "status"
        assert config.enabled is True

    def test_full_config(self) -> None:
        """Test EntitySyncConfig with all fields."""
        config = EntitySyncConfig(
            remote_entity="issue",
            sync_mode="outbound",
            conflict_resolution="local_wins",
            field_mapping={"title": "summary", "body": "description"},
            state_field="state",
            enabled=False,
        )

        assert config.remote_entity == "issue"
        assert config.sync_mode == "outbound"
        assert config.conflict_resolution == "local_wins"
        assert config.field_mapping == {"title": "summary", "body": "description"}
        assert config.state_field == "state"
        assert config.enabled is False

    def test_valid_sync_modes(self) -> None:
        """Test that valid sync modes are accepted."""
        for mode in ("inbound", "outbound", "bidirectional"):
            config = EntitySyncConfig(remote_entity="issue", sync_mode=mode)
            assert config.sync_mode == mode

    def test_invalid_sync_mode_rejected(self) -> None:
        """Test that invalid sync mode raises ValueError."""
        with pytest.raises(ValueError, match="sync_mode must be one of"):
            EntitySyncConfig(remote_entity="issue", sync_mode="invalid")

    def test_valid_conflict_resolutions(self) -> None:
        """Test that valid conflict resolutions are accepted."""
        for resolution in ("local_wins", "remote_wins", "newest_wins"):
            config = EntitySyncConfig(
                remote_entity="issue", conflict_resolution=resolution
            )
            assert config.conflict_resolution == resolution

    def test_invalid_conflict_resolution_rejected(self) -> None:
        """Test that invalid conflict resolution raises ValueError."""
        with pytest.raises(ValueError, match="conflict_resolution must be one of"):
            EntitySyncConfig(remote_entity="issue", conflict_resolution="invalid")

    def test_frozen_dataclass(self) -> None:
        """Test that EntitySyncConfig is immutable."""
        config = EntitySyncConfig(remote_entity="issue")

        with pytest.raises(AttributeError):
            config.remote_entity = "other"  # type: ignore[misc]


class TestProviderConfig:
    """Tests for ProviderConfig dataclass."""

    def test_minimal_config(self) -> None:
        """Test ProviderConfig with only required fields."""
        adapter_config = MockAdapterConfig(api_key="test-key")

        config = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=adapter_config,
        )

        assert config.name == "jira"
        assert config.adapter_class is MockAdapter
        assert config.config is adapter_config
        assert config.webhook_secret is None
        assert config.entities == {}
        assert config.retry_config is None
        assert config.enabled is True

    def test_full_config(self) -> None:
        """Test ProviderConfig with all fields."""
        adapter_config = MockAdapterConfig(api_key="test-key")
        retry = RetryConfig(max_attempts=5)
        entities = {"Task": EntitySyncConfig(remote_entity="issue")}

        config = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=adapter_config,
            webhook_secret="secret123",
            entities=entities,
            retry_config=retry,
            enabled=False,
        )

        assert config.name == "jira"
        assert config.config.api_key == "test-key"
        assert config.webhook_secret == "secret123"
        assert config.entities == entities
        assert config.retry_config is retry
        assert config.enabled is False

    def test_empty_name_rejected(self) -> None:
        """Test that empty provider name raises ValueError."""
        with pytest.raises(ValueError, match="Provider name cannot be empty"):
            ProviderConfig(
                name="",
                adapter_class=MockAdapter,
                config=MockAdapterConfig(api_key="test"),
            )

    def test_invalid_name_rejected(self) -> None:
        """Test that invalid provider name raises ValueError."""
        with pytest.raises(ValueError, match="must be alphanumeric"):
            ProviderConfig(
                name="invalid name!",
                adapter_class=MockAdapter,
                config=MockAdapterConfig(api_key="test"),
            )

    def test_valid_names_accepted(self) -> None:
        """Test that valid provider names are accepted."""
        valid_names = ["jira", "salesforce", "my_provider", "provider-1", "Provider_2"]

        for name in valid_names:
            config = ProviderConfig(
                name=name,
                adapter_class=MockAdapter,
                config=MockAdapterConfig(api_key="test"),
            )
            assert config.name == name

    def test_config_type_validation(self) -> None:
        """Test that config type is validated against adapter_class.config_class."""
        # Wrong config type should raise TypeError
        with pytest.raises(TypeError, match="config must be MockAdapterConfig"):
            ProviderConfig(
                name="jira",
                adapter_class=MockAdapter,
                config={"api_key": "test"},  # dict instead of MockAdapterConfig
            )


class TestIntegrationConfig:
    """Tests for IntegrationConfig dataclass."""

    def test_empty_config(self) -> None:
        """Test IntegrationConfig with no providers."""
        config = IntegrationConfig()

        assert config.providers == []
        assert isinstance(config.default_retry_config, RetryConfig)

    def test_with_providers(self) -> None:
        """Test IntegrationConfig with providers."""
        provider = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )
        config = IntegrationConfig(providers=[provider])

        assert len(config.providers) == 1
        assert config.providers[0].name == "jira"

    def test_with_custom_retry_config(self) -> None:
        """Test IntegrationConfig with custom retry config."""
        retry = RetryConfig(max_attempts=10)
        config = IntegrationConfig(default_retry_config=retry)

        assert config.default_retry_config.max_attempts == 10

    def test_get_provider_found(self) -> None:
        """Test get_provider returns provider when found."""
        provider = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
        )
        config = IntegrationConfig(providers=[provider])

        result = config.get_provider("jira")
        assert result is provider

    def test_get_provider_not_found(self) -> None:
        """Test get_provider returns None when not found."""
        config = IntegrationConfig()

        result = config.get_provider("jira")
        assert result is None

    def test_get_enabled_providers(self) -> None:
        """Test get_enabled_providers filters disabled providers."""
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

        result = config.get_enabled_providers()

        assert len(result) == 1
        assert result[0].name == "jira"

    def test_get_enabled_providers_empty(self) -> None:
        """Test get_enabled_providers returns empty list when all disabled."""
        disabled = ProviderConfig(
            name="jira",
            adapter_class=MockAdapter,
            config=MockAdapterConfig(api_key="test"),
            enabled=False,
        )
        config = IntegrationConfig(providers=[disabled])

        result = config.get_enabled_providers()
        assert result == []
