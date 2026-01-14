"""Tests for IntegrationCapability."""

import pytest

from pattern_stack.atoms.capabilities import IntegrationCapability
from pattern_stack.atoms.integrations.types import SyncMode


@pytest.mark.unit
class TestIntegrationCapabilityInit:
    """Test IntegrationCapability initialization."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        capability = IntegrationCapability()

        assert capability.providers == []
        assert capability.sync_mode == SyncMode.BIDIRECTIONAL
        assert capability.state_field == "status"
        assert capability.remote_entity is None
        assert capability.conflict_resolution == "newest_wins"
        assert capability.expose_api is True

    def test_custom_providers(self) -> None:
        """Test setting providers."""
        capability = IntegrationCapability(providers=["linear", "jira"])

        assert capability.providers == ["linear", "jira"]

    def test_inbound_sync_mode(self) -> None:
        """Test inbound sync mode."""
        capability = IntegrationCapability(sync_mode=SyncMode.INBOUND)

        assert capability.sync_mode == SyncMode.INBOUND

    def test_outbound_sync_mode(self) -> None:
        """Test outbound sync mode."""
        capability = IntegrationCapability(sync_mode=SyncMode.OUTBOUND)

        assert capability.sync_mode == SyncMode.OUTBOUND

    def test_manual_sync_mode(self) -> None:
        """Test manual sync mode."""
        capability = IntegrationCapability(sync_mode=SyncMode.MANUAL)

        assert capability.sync_mode == SyncMode.MANUAL

    def test_custom_state_field(self) -> None:
        """Test custom state field."""
        capability = IntegrationCapability(state_field="workflow_state")

        assert capability.state_field == "workflow_state"

    def test_none_state_field(self) -> None:
        """Test None state field (for entities without state)."""
        capability = IntegrationCapability(state_field=None)

        assert capability.state_field is None

    def test_custom_remote_entity(self) -> None:
        """Test custom remote entity name."""
        capability = IntegrationCapability(remote_entity="Issue")

        assert capability.remote_entity == "Issue"

    def test_conflict_resolution_local_wins(self) -> None:
        """Test local_wins conflict resolution."""
        capability = IntegrationCapability(conflict_resolution="local_wins")

        assert capability.conflict_resolution == "local_wins"

    def test_conflict_resolution_remote_wins(self) -> None:
        """Test remote_wins conflict resolution."""
        capability = IntegrationCapability(conflict_resolution="remote_wins")

        assert capability.conflict_resolution == "remote_wins"

    def test_disable_api(self) -> None:
        """Test disabling API exposure."""
        capability = IntegrationCapability(expose_api=False)

        assert capability.expose_api is False


@pytest.mark.unit
class TestIntegrationCapabilityConfigure:
    """Test IntegrationCapability.configure() method."""

    def test_configure_returns_dict(self) -> None:
        """Test that configure returns a configuration dict."""

        class TestModel:
            pass

        capability = IntegrationCapability(providers=["linear"])
        config = capability.configure(TestModel)

        assert isinstance(config, dict)
        assert "providers" in config

    def test_configure_returns_providers(self) -> None:
        """Test that providers are returned correctly."""

        class TestModel:
            pass

        capability = IntegrationCapability(providers=["linear", "jira"])
        config = capability.configure(TestModel)

        assert config["providers"] == ["linear", "jira"]

    def test_configure_returns_sync_mode_as_string(self) -> None:
        """Test that sync_mode is returned as string value."""

        class TestModel:
            pass

        capability = IntegrationCapability(sync_mode=SyncMode.OUTBOUND)
        config = capability.configure(TestModel)

        assert config["sync_mode"] == "outbound"

    def test_configure_returns_state_field(self) -> None:
        """Test that state_field is returned correctly."""

        class TestModel:
            pass

        capability = IntegrationCapability(state_field="workflow_state")
        config = capability.configure(TestModel)

        assert config["state_field"] == "workflow_state"

    def test_configure_returns_remote_entity_when_set(self) -> None:
        """Test that remote_entity is returned when explicitly set."""

        class TestModel:
            pass

        capability = IntegrationCapability(remote_entity="Issue")
        config = capability.configure(TestModel)

        assert config["remote_entity"] == "Issue"

    def test_configure_defaults_remote_entity_to_model_name(self) -> None:
        """Test that remote_entity defaults to model class name."""

        class Task:
            pass

        capability = IntegrationCapability()  # remote_entity=None
        config = capability.configure(Task)

        assert config["remote_entity"] == "Task"

    def test_configure_returns_conflict_resolution(self) -> None:
        """Test that conflict_resolution is returned correctly."""

        class TestModel:
            pass

        capability = IntegrationCapability(conflict_resolution="remote_wins")
        config = capability.configure(TestModel)

        assert config["conflict_resolution"] == "remote_wins"

    def test_configure_returns_all_expected_keys(self) -> None:
        """Test that configure returns all expected configuration keys."""

        class TestModel:
            pass

        capability = IntegrationCapability(providers=["linear"])
        config = capability.configure(TestModel)

        expected_keys = {
            "providers",
            "sync_mode",
            "state_field",
            "remote_entity",
            "conflict_resolution",
        }
        assert set(config.keys()) == expected_keys


@pytest.mark.unit
class TestIntegrationCapabilityProtocol:
    """Test IntegrationCapability implements the Capability protocol."""

    def test_implements_capability_protocol(self) -> None:
        """Test that IntegrationCapability implements the Capability protocol."""
        from pattern_stack.atoms.capabilities.protocol import Capability

        capability = IntegrationCapability()
        assert isinstance(capability, Capability)

    def test_has_configure_method(self) -> None:
        """Test that IntegrationCapability has configure method."""
        capability = IntegrationCapability()
        assert hasattr(capability, "configure")
        assert callable(capability.configure)

    def test_has_get_router_method(self) -> None:
        """Test that IntegrationCapability has get_router method."""
        capability = IntegrationCapability()
        assert hasattr(capability, "get_router")
        assert callable(capability.get_router)


@pytest.mark.unit
class TestIntegrationCapabilityGetRouter:
    """Test IntegrationCapability.get_router() method."""

    def test_returns_none_when_api_disabled(self) -> None:
        """Test that get_router returns None when expose_api is False."""

        class TestModel:
            pass

        capability = IntegrationCapability(expose_api=False)

        router = capability.get_router(TestModel)
        assert router is None

    def test_returns_router_when_api_enabled(self) -> None:
        """Test that get_router returns a router when expose_api is True."""
        from fastapi import APIRouter

        class TestModel:
            __name__ = "TestModel"

        capability = IntegrationCapability(providers=["linear"], expose_api=True)

        router = capability.get_router(TestModel)
        assert router is not None
        assert isinstance(router, APIRouter)

    def test_router_has_sync_status_endpoint(self) -> None:
        """Test that the router has the sync-status endpoint."""

        class TestModel:
            __name__ = "TestModel"

        capability = IntegrationCapability(providers=["linear"], expose_api=True)

        router = capability.get_router(TestModel)
        assert router is not None

        # Check that there's at least one route
        assert len(router.routes) > 0

        # Check route paths
        route_paths = {route.path for route in router.routes}
        assert "/{entity_id}/sync-status" in route_paths

    def test_router_has_sync_trigger_endpoint(self) -> None:
        """Test that the router has the sync trigger endpoint."""

        class TestModel:
            __name__ = "TestModel"

        capability = IntegrationCapability(providers=["linear"], expose_api=True)

        router = capability.get_router(TestModel)
        assert router is not None

        # Check route paths
        route_paths = {route.path for route in router.routes}
        assert "/{entity_id}/sync" in route_paths

    def test_router_accepts_db_dependency(self) -> None:
        """Test that get_router accepts a custom db_dependency."""

        class TestModel:
            __name__ = "TestModel"

        async def custom_get_db():
            yield None

        capability = IntegrationCapability(providers=["linear"], expose_api=True)

        router = capability.get_router(TestModel, db_dependency=custom_get_db)
        assert router is not None


@pytest.mark.unit
class TestIntegrationCapabilityRepr:
    """Test IntegrationCapability string representation."""

    def test_repr_with_providers(self) -> None:
        """Test repr with providers."""
        capability = IntegrationCapability(providers=["linear", "jira"])
        repr_str = repr(capability)

        assert "linear" in repr_str
        assert "jira" in repr_str

    def test_repr_no_providers(self) -> None:
        """Test repr without providers."""
        capability = IntegrationCapability()
        repr_str = repr(capability)

        assert "none" in repr_str

    def test_repr_sync_mode(self) -> None:
        """Test repr shows sync mode."""
        capability = IntegrationCapability(sync_mode=SyncMode.OUTBOUND)
        repr_str = repr(capability)

        assert "outbound" in repr_str

    def test_repr_api_enabled(self) -> None:
        """Test repr with API enabled."""
        capability = IntegrationCapability(expose_api=True)
        repr_str = repr(capability)

        assert "api" in repr_str
        assert "no-api" not in repr_str

    def test_repr_api_disabled(self) -> None:
        """Test repr with API disabled."""
        capability = IntegrationCapability(expose_api=False)
        repr_str = repr(capability)

        assert "no-api" in repr_str


@pytest.mark.unit
class TestIntegrationCapabilityFrozen:
    """Test IntegrationCapability is frozen (immutable)."""

    def test_is_frozen_dataclass(self) -> None:
        """Test that IntegrationCapability is immutable."""
        capability = IntegrationCapability(providers=["linear"])

        # Should raise FrozenInstanceError when trying to modify
        with pytest.raises(AttributeError):
            capability.providers = ["jira"]  # type: ignore

        with pytest.raises(AttributeError):
            capability.sync_mode = SyncMode.OUTBOUND  # type: ignore
