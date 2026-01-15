"""Tests for SyncCapability (protocol-based sync configuration)."""

from typing import Protocol, runtime_checkable

import pytest

from pattern_stack.atoms.capabilities import SyncCapability
from pattern_stack.atoms.integrations.protocols import (
    DocumentFields,
    DocumentProtocol,
    TaskFields,
    TaskProtocol,
    get_protocol_field_names,
    get_synced_fields,
)


@pytest.mark.unit
class TestSyncCapabilityInit:
    """Test SyncCapability initialization."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        capability = SyncCapability()

        assert capability.bindings == {}
        assert capability.providers == []
        assert capability.protocols == []
        assert capability.conflict_resolution == "newest_wins"
        assert capability.expose_api is True
        assert capability.field_overrides == {}

    def test_single_protocol_binding(self) -> None:
        """Test binding a single protocol to providers."""
        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
        )

        assert TaskProtocol in capability.bindings
        assert capability.bindings[TaskProtocol] == ["linear"]
        assert capability.providers == ["linear"]
        assert capability.protocols == [TaskProtocol]

    def test_multiple_protocol_bindings(self) -> None:
        """Test binding multiple protocols to different providers."""
        capability = SyncCapability(
            bindings={
                TaskProtocol: ["linear", "jira"],
                DocumentProtocol: ["notion"],
            },
        )

        assert len(capability.bindings) == 2
        assert capability.bindings[TaskProtocol] == ["linear", "jira"]
        assert capability.bindings[DocumentProtocol] == ["notion"]
        # Providers should be deduplicated and sorted
        assert set(capability.providers) == {"linear", "jira", "notion"}

    def test_conflict_resolution_local_wins(self) -> None:
        """Test local_wins conflict resolution."""
        capability = SyncCapability(conflict_resolution="local_wins")

        assert capability.conflict_resolution == "local_wins"

    def test_conflict_resolution_remote_wins(self) -> None:
        """Test remote_wins conflict resolution."""
        capability = SyncCapability(conflict_resolution="remote_wins")

        assert capability.conflict_resolution == "remote_wins"

    def test_disable_api(self) -> None:
        """Test disabling API exposure."""
        capability = SyncCapability(expose_api=False)

        assert capability.expose_api is False

    def test_field_overrides(self) -> None:
        """Test field override mapping."""
        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
            field_overrides={"my_status": "status"},
        )

        assert capability.field_overrides == {"my_status": "status"}


@pytest.mark.unit
class TestSyncCapabilityProviderHelpers:
    """Test SyncCapability provider helper methods."""

    def test_get_providers_for_protocol(self) -> None:
        """Test getting providers for a specific protocol."""
        capability = SyncCapability(
            bindings={
                TaskProtocol: ["linear", "jira"],
                DocumentProtocol: ["notion"],
            },
        )

        assert capability.get_providers_for_protocol(TaskProtocol) == ["linear", "jira"]
        assert capability.get_providers_for_protocol(DocumentProtocol) == ["notion"]

    def test_get_providers_for_unbound_protocol(self) -> None:
        """Test getting providers for a protocol not in bindings."""
        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
        )

        # Create a custom protocol not in bindings
        @runtime_checkable
        class CustomProtocol(Protocol):
            name: str

        assert capability.get_providers_for_protocol(CustomProtocol) == []


@pytest.mark.unit
class TestSyncCapabilityConfigure:
    """Test SyncCapability.configure() method."""

    def test_configure_returns_dict(self) -> None:
        """Test that configure returns a configuration dict."""

        class TestModel:
            pass

        capability = SyncCapability(bindings={TaskProtocol: ["linear"]})
        config = capability.configure(TestModel)

        assert isinstance(config, dict)

    def test_configure_returns_bindings_with_string_keys(self) -> None:
        """Test that bindings have protocol names as string keys."""

        class TestModel:
            pass

        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
        )
        config = capability.configure(TestModel)

        # Bindings should have protocol __name__ as key
        assert "bindings" in config
        assert "TaskProtocol" in config["bindings"]
        assert config["bindings"]["TaskProtocol"] == ["linear"]

    def test_configure_returns_providers(self) -> None:
        """Test that providers list is returned."""

        class TestModel:
            pass

        capability = SyncCapability(
            bindings={TaskProtocol: ["linear", "jira"]},
        )
        config = capability.configure(TestModel)

        assert "providers" in config
        assert set(config["providers"]) == {"linear", "jira"}

    def test_configure_returns_conflict_resolution(self) -> None:
        """Test that conflict_resolution is returned correctly."""

        class TestModel:
            pass

        capability = SyncCapability(conflict_resolution="remote_wins")
        config = capability.configure(TestModel)

        assert config["conflict_resolution"] == "remote_wins"

    def test_configure_returns_field_overrides(self) -> None:
        """Test that field_overrides is returned correctly."""

        class TestModel:
            pass

        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
            field_overrides={"local_name": "protocol_name"},
        )
        config = capability.configure(TestModel)

        assert config["field_overrides"] == {"local_name": "protocol_name"}

    def test_configure_returns_all_expected_keys(self) -> None:
        """Test that configure returns all expected configuration keys."""

        class TestModel:
            pass

        capability = SyncCapability(bindings={TaskProtocol: ["linear"]})
        config = capability.configure(TestModel)

        expected_keys = {
            "bindings",
            "providers",
            "conflict_resolution",
            "field_overrides",
        }
        assert set(config.keys()) == expected_keys


@pytest.mark.unit
class TestSyncCapabilityProtocol:
    """Test SyncCapability implements the Capability protocol."""

    def test_implements_capability_protocol(self) -> None:
        """Test that SyncCapability implements the Capability protocol."""
        from pattern_stack.atoms.capabilities.protocol import Capability

        capability = SyncCapability()
        assert isinstance(capability, Capability)

    def test_has_configure_method(self) -> None:
        """Test that SyncCapability has configure method."""
        capability = SyncCapability()
        assert hasattr(capability, "configure")
        assert callable(capability.configure)

    def test_has_get_router_method(self) -> None:
        """Test that SyncCapability has get_router method."""
        capability = SyncCapability()
        assert hasattr(capability, "get_router")
        assert callable(capability.get_router)


@pytest.mark.unit
class TestSyncCapabilityGetRouter:
    """Test SyncCapability.get_router() method."""

    def test_returns_none_when_api_disabled(self) -> None:
        """Test that get_router returns None when expose_api is False."""

        class TestModel:
            pass

        capability = SyncCapability(expose_api=False)

        router = capability.get_router(TestModel)
        assert router is None

    def test_returns_router_when_api_enabled(self) -> None:
        """Test that get_router returns a router when expose_api is True."""
        from fastapi import APIRouter

        class TestModel:
            __name__ = "TestModel"

        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
            expose_api=True,
        )

        router = capability.get_router(TestModel)
        assert router is not None
        assert isinstance(router, APIRouter)

    def test_router_has_sync_status_endpoint(self) -> None:
        """Test that the router has the sync-status endpoint."""

        class TestModel:
            __name__ = "TestModel"

        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
            expose_api=True,
        )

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

        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
            expose_api=True,
        )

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

        capability = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
            expose_api=True,
        )

        router = capability.get_router(TestModel, db_dependency=custom_get_db)
        assert router is not None


@pytest.mark.unit
class TestSyncCapabilityRepr:
    """Test SyncCapability string representation."""

    def test_repr_with_protocols_and_providers(self) -> None:
        """Test repr with protocols and providers."""
        capability = SyncCapability(
            bindings={TaskProtocol: ["linear", "jira"]},
        )
        repr_str = repr(capability)

        assert "TaskProtocol" in repr_str
        assert "linear" in repr_str
        assert "jira" in repr_str

    def test_repr_no_bindings(self) -> None:
        """Test repr without bindings."""
        capability = SyncCapability()
        repr_str = repr(capability)

        assert "protocols=[none]" in repr_str
        assert "providers=[none]" in repr_str

    def test_repr_api_enabled(self) -> None:
        """Test repr with API enabled."""
        capability = SyncCapability(expose_api=True)
        repr_str = repr(capability)

        assert "api" in repr_str
        assert "no-api" not in repr_str

    def test_repr_api_disabled(self) -> None:
        """Test repr with API disabled."""
        capability = SyncCapability(expose_api=False)
        repr_str = repr(capability)

        assert "no-api" in repr_str


@pytest.mark.unit
class TestSyncCapabilityFrozen:
    """Test SyncCapability is frozen (immutable)."""

    def test_is_frozen_dataclass(self) -> None:
        """Test that SyncCapability is immutable."""
        capability = SyncCapability(bindings={TaskProtocol: ["linear"]})

        # Should raise FrozenInstanceError when trying to modify
        with pytest.raises(AttributeError):
            capability.bindings = {}  # type: ignore

        with pytest.raises(AttributeError):
            capability.expose_api = False  # type: ignore


@pytest.mark.unit
class TestProtocolFieldDefinitions:
    """Test protocol field definitions."""

    def test_task_fields_has_expected_fields(self) -> None:
        """Test TaskFields has expected canonical fields."""
        field_names = get_protocol_field_names(TaskProtocol)

        assert "title" in field_names
        assert "description" in field_names
        assert "status" in field_names
        assert "priority" in field_names
        assert "assignee_id" in field_names
        assert "due_date" in field_names

    def test_document_fields_has_expected_fields(self) -> None:
        """Test DocumentFields has expected canonical fields."""
        field_names = get_protocol_field_names(DocumentProtocol)

        assert "title" in field_names
        assert "content" in field_names
        assert "parent_id" in field_names
        assert "author_id" in field_names
        assert "published_at" in field_names

    def test_task_fields_dataclass_is_frozen(self) -> None:
        """Test TaskFields is frozen."""
        task = TaskFields(title="Test")

        with pytest.raises(AttributeError):
            task.title = "Changed"  # type: ignore

    def test_document_fields_dataclass_is_frozen(self) -> None:
        """Test DocumentFields is frozen."""
        doc = DocumentFields(title="Test")

        with pytest.raises(AttributeError):
            doc.title = "Changed"  # type: ignore


@pytest.mark.unit
class TestConventionBasedFieldMatching:
    """Test convention-based field matching."""

    def test_get_synced_fields_matches_protocol(self) -> None:
        """Test that model fields matching protocol are identified."""
        from dataclasses import dataclass

        @dataclass
        class TaskModel:
            title: str
            status: str
            internal_notes: str  # Not in TaskFields

        synced = get_synced_fields(TaskModel, TaskProtocol)

        assert "title" in synced
        assert "status" in synced
        assert "internal_notes" not in synced

    def test_get_synced_fields_returns_sorted_list(self) -> None:
        """Test that synced fields are returned sorted."""
        from dataclasses import dataclass

        @dataclass
        class TaskModel:
            status: str
            title: str
            description: str

        synced = get_synced_fields(TaskModel, TaskProtocol)

        # Should be alphabetically sorted
        assert synced == sorted(synced)

    def test_get_synced_fields_empty_for_unregistered_protocol(self) -> None:
        """Test that unregistered protocols return empty list."""
        from dataclasses import dataclass

        @runtime_checkable
        class UnknownProtocol(Protocol):
            foo: str

        @dataclass
        class SomeModel:
            foo: str

        synced = get_synced_fields(SomeModel, UnknownProtocol)

        assert synced == []

    def test_get_protocol_field_names_for_unknown_protocol(self) -> None:
        """Test that unknown protocol returns empty set."""

        @runtime_checkable
        class UnknownProtocol(Protocol):
            foo: str

        field_names = get_protocol_field_names(UnknownProtocol)

        assert field_names == set()


@pytest.mark.unit
class TestBackwardCompatibilityAlias:
    """Test IntegrationCapability backward compatibility alias."""

    def test_integration_capability_is_sync_capability(self) -> None:
        """Test that IntegrationCapability is an alias for SyncCapability."""
        from pattern_stack.atoms.capabilities import IntegrationCapability

        assert IntegrationCapability is SyncCapability

    def test_can_import_from_capabilities(self) -> None:
        """Test that both names can be imported."""
        from pattern_stack.atoms.capabilities import (
            IntegrationCapability,
            SyncCapability,
        )

        assert IntegrationCapability is SyncCapability
