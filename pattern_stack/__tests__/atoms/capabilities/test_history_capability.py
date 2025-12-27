"""Tests for HistoryCapability."""

import pytest

from pattern_stack.atoms.capabilities import HistoryCapability


@pytest.mark.unit
class TestHistoryCapabilityInit:
    """Test HistoryCapability initialization."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        capability = HistoryCapability()

        assert capability.track_changes is True
        assert capability.track_state is True
        assert capability.fields == ["*"]
        assert capability.exclude == ["updated_at"]
        assert capability.retention is None
        assert capability.expose_api is True

    def test_custom_fields(self) -> None:
        """Test tracking specific fields."""
        capability = HistoryCapability(fields=["price", "quantity"])

        assert capability.fields == ["price", "quantity"]

    def test_custom_exclude(self) -> None:
        """Test excluding specific fields."""
        capability = HistoryCapability(exclude=["internal_notes", "cache"])

        assert capability.exclude == ["internal_notes", "cache"]

    def test_retention_setting(self) -> None:
        """Test retention period configuration."""
        capability = HistoryCapability(retention="90d")

        assert capability.retention == "90d"

    def test_disable_change_tracking(self) -> None:
        """Test disabling change tracking."""
        capability = HistoryCapability(track_changes=False)

        assert capability.track_changes is False
        assert capability.track_state is True  # Still enabled

    def test_disable_state_tracking(self) -> None:
        """Test disabling state tracking."""
        capability = HistoryCapability(track_state=False)

        assert capability.track_changes is True  # Still enabled
        assert capability.track_state is False

    def test_disable_api(self) -> None:
        """Test disabling API exposure."""
        capability = HistoryCapability(expose_api=False)

        assert capability.expose_api is False


@pytest.mark.unit
class TestHistoryCapabilityConfigure:
    """Test HistoryCapability.configure() method."""

    def test_configure_returns_dict(self) -> None:
        """Test that configure returns a configuration dict."""

        class TestModel:
            pass

        capability = HistoryCapability()
        config = capability.configure(TestModel)

        assert isinstance(config, dict)
        assert "track_changes" in config

    def test_configure_returns_track_changes_true(self) -> None:
        """Test that track_changes is returned correctly when True."""

        class TestModel:
            pass

        capability = HistoryCapability(track_changes=True)
        config = capability.configure(TestModel)

        assert config["track_changes"] is True

    def test_configure_returns_track_changes_false(self) -> None:
        """Test that track_changes is returned correctly when False."""

        class TestModel:
            pass

        capability = HistoryCapability(track_changes=False)
        config = capability.configure(TestModel)

        assert config["track_changes"] is False

    def test_configure_returns_track_changes_fields(self) -> None:
        """Test that track_changes_fields is returned correctly."""

        class TestModel:
            pass

        capability = HistoryCapability(fields=["price", "stock"])
        config = capability.configure(TestModel)

        assert config["track_changes_fields"] == ["price", "stock"]

    def test_configure_returns_default_fields(self) -> None:
        """Test that default fields are returned as ['*']."""

        class TestModel:
            pass

        capability = HistoryCapability()
        config = capability.configure(TestModel)

        assert config["track_changes_fields"] == ["*"]

    def test_configure_returns_track_changes_exclude(self) -> None:
        """Test that track_changes_exclude is returned correctly."""

        class TestModel:
            pass

        capability = HistoryCapability(exclude=["cache", "temp"])
        config = capability.configure(TestModel)

        assert config["track_changes_exclude"] == ["cache", "temp"]

    def test_configure_returns_default_exclude(self) -> None:
        """Test that default exclude is returned as ['updated_at']."""

        class TestModel:
            pass

        capability = HistoryCapability()
        config = capability.configure(TestModel)

        assert config["track_changes_exclude"] == ["updated_at"]

    def test_configure_returns_emit_state_transitions(self) -> None:
        """Test that emit_state_transitions is returned correctly."""

        class TestModel:
            pass

        capability = HistoryCapability(track_state=True)
        config = capability.configure(TestModel)

        assert config["emit_state_transitions"] is True

    def test_configure_returns_emit_state_transitions_false(self) -> None:
        """Test that emit_state_transitions is returned correctly when False."""

        class TestModel:
            pass

        capability = HistoryCapability(track_state=False)
        config = capability.configure(TestModel)

        assert config["emit_state_transitions"] is False

    def test_configure_returns_retention(self) -> None:
        """Test that retention settings are returned when set."""

        class TestModel:
            pass

        capability = HistoryCapability(retention="365d")
        config = capability.configure(TestModel)

        assert config["change_retention"] == "365d"
        assert config["event_retention"] == "365d"

    def test_configure_no_retention_when_none(self) -> None:
        """Test that retention keys are not in config when None."""

        class TestModel:
            pass

        capability = HistoryCapability(retention=None)
        config = capability.configure(TestModel)

        assert "change_retention" not in config
        assert "event_retention" not in config

    def test_configure_returns_all_expected_keys(self) -> None:
        """Test that configure returns all expected configuration keys."""

        class TestModel:
            pass

        capability = HistoryCapability(retention="30d")
        config = capability.configure(TestModel)

        expected_keys = {
            "track_changes",
            "track_changes_fields",
            "track_changes_exclude",
            "emit_state_transitions",
            "change_retention",
            "event_retention",
        }
        assert set(config.keys()) == expected_keys


@pytest.mark.unit
class TestHistoryCapabilityProtocol:
    """Test HistoryCapability implements the Capability protocol."""

    def test_implements_capability_protocol(self) -> None:
        """Test that HistoryCapability implements the Capability protocol."""
        from pattern_stack.atoms.capabilities.protocol import Capability

        capability = HistoryCapability()
        assert isinstance(capability, Capability)

    def test_has_configure_method(self) -> None:
        """Test that HistoryCapability has configure method."""
        capability = HistoryCapability()
        assert hasattr(capability, "configure")
        assert callable(capability.configure)

    def test_has_get_router_method(self) -> None:
        """Test that HistoryCapability has get_router method."""
        capability = HistoryCapability()
        assert hasattr(capability, "get_router")
        assert callable(capability.get_router)


@pytest.mark.unit
class TestHistoryCapabilityGetRouter:
    """Test HistoryCapability.get_router() method."""

    def test_returns_none_when_api_disabled(self) -> None:
        """Test that get_router returns None when expose_api is False."""

        class TestModel:
            pass

        capability = HistoryCapability(expose_api=False)

        router = capability.get_router(TestModel)
        assert router is None

    def test_returns_router_when_api_enabled(self) -> None:
        """Test that get_router returns a router when expose_api is True."""
        from fastapi import APIRouter

        class TestModel:
            __name__ = "TestModel"

        capability = HistoryCapability(expose_api=True)

        router = capability.get_router(TestModel)
        assert router is not None
        assert isinstance(router, APIRouter)

    def test_router_has_history_endpoint(self) -> None:
        """Test that the router has the history endpoint."""

        class TestModel:
            __name__ = "TestModel"

        capability = HistoryCapability(expose_api=True)

        router = capability.get_router(TestModel)
        assert router is not None

        # Check that there's at least one route
        assert len(router.routes) > 0

        # Check route path
        route_paths = {route.path for route in router.routes}
        assert "/history" in route_paths

    def test_router_accepts_db_dependency(self) -> None:
        """Test that get_router accepts a custom db_dependency."""

        class TestModel:
            __name__ = "TestModel"

        async def custom_get_db():
            yield None

        capability = HistoryCapability(expose_api=True)

        router = capability.get_router(TestModel, db_dependency=custom_get_db)
        assert router is not None


@pytest.mark.unit
class TestHistoryCapabilityRepr:
    """Test HistoryCapability string representation."""

    def test_repr_full_tracking(self) -> None:
        """Test repr with both change and state tracking."""
        capability = HistoryCapability()
        repr_str = repr(capability)

        assert "changes+state" in repr_str
        assert "api" in repr_str
        assert "forever" in repr_str

    def test_repr_changes_only(self) -> None:
        """Test repr with only change tracking."""
        capability = HistoryCapability(track_state=False)
        repr_str = repr(capability)

        assert "changes" in repr_str
        assert "state" not in repr_str.replace("changes+state", "")

    def test_repr_state_only(self) -> None:
        """Test repr with only state tracking."""
        capability = HistoryCapability(track_changes=False)
        repr_str = repr(capability)

        assert "state" in repr_str
        assert "changes" not in repr_str.replace("changes+state", "")

    def test_repr_no_tracking(self) -> None:
        """Test repr with no tracking."""
        capability = HistoryCapability(track_changes=False, track_state=False)
        repr_str = repr(capability)

        assert "none" in repr_str

    def test_repr_no_api(self) -> None:
        """Test repr without API."""
        capability = HistoryCapability(expose_api=False)
        repr_str = repr(capability)

        assert "no-api" in repr_str

    def test_repr_with_retention(self) -> None:
        """Test repr with retention."""
        capability = HistoryCapability(retention="30d")
        repr_str = repr(capability)

        assert "30d" in repr_str
