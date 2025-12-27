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
class TestHistoryCapabilityApply:
    """Test HistoryCapability.apply() method."""

    def test_creates_pattern_class_if_missing(self) -> None:
        """Test that apply creates Pattern class if it doesn't exist."""

        class TestModel:
            pass

        capability = HistoryCapability()
        capability.apply(TestModel)

        assert hasattr(TestModel, "Pattern")
        assert TestModel.Pattern.track_changes is True

    def test_updates_existing_pattern_class(self) -> None:
        """Test that apply updates existing Pattern class."""

        class TestModel:
            class Pattern:
                some_other_setting = "value"

        capability = HistoryCapability()
        capability.apply(TestModel)

        # Original setting preserved
        assert TestModel.Pattern.some_other_setting == "value"
        # New settings added
        assert TestModel.Pattern.track_changes is True

    def test_sets_track_changes(self) -> None:
        """Test that track_changes is set correctly."""

        class TestModel:
            pass

        capability = HistoryCapability(track_changes=False)
        capability.apply(TestModel)

        assert TestModel.Pattern.track_changes is False

    def test_sets_track_changes_fields(self) -> None:
        """Test that track_changes_fields is set correctly."""

        class TestModel:
            pass

        capability = HistoryCapability(fields=["price", "stock"])
        capability.apply(TestModel)

        assert TestModel.Pattern.track_changes_fields == ["price", "stock"]

    def test_sets_track_changes_exclude(self) -> None:
        """Test that track_changes_exclude is set correctly."""

        class TestModel:
            pass

        capability = HistoryCapability(exclude=["cache", "temp"])
        capability.apply(TestModel)

        assert TestModel.Pattern.track_changes_exclude == ["cache", "temp"]

    def test_sets_emit_state_transitions(self) -> None:
        """Test that emit_state_transitions is set correctly."""

        class TestModel:
            pass

        capability = HistoryCapability(track_state=True)
        capability.apply(TestModel)

        assert TestModel.Pattern.emit_state_transitions is True

    def test_sets_retention(self) -> None:
        """Test that retention settings are applied."""

        class TestModel:
            pass

        capability = HistoryCapability(retention="365d")
        capability.apply(TestModel)

        assert TestModel.Pattern.change_retention == "365d"
        assert TestModel.Pattern.event_retention == "365d"

    def test_no_retention_when_none(self) -> None:
        """Test that retention is not set when None."""

        class TestModel:
            pass

        capability = HistoryCapability(retention=None)
        capability.apply(TestModel)

        # Should not have retention attributes
        assert not hasattr(TestModel.Pattern, "change_retention")
        assert not hasattr(TestModel.Pattern, "event_retention")


@pytest.mark.unit
class TestHistoryCapabilityGetRouter:
    """Test HistoryCapability.get_router() method."""

    def test_returns_none_when_api_disabled(self) -> None:
        """Test that get_router returns None when expose_api is False."""

        class TestModel:
            pass

        capability = HistoryCapability(expose_api=False)
        capability.apply(TestModel)

        router = capability.get_router(TestModel)
        assert router is None

    def test_returns_router_when_api_enabled(self) -> None:
        """Test that get_router returns a router when expose_api is True."""
        from fastapi import APIRouter

        class TestModel:
            __name__ = "TestModel"

        capability = HistoryCapability(expose_api=True)
        capability.apply(TestModel)

        router = capability.get_router(TestModel)
        assert router is not None
        assert isinstance(router, APIRouter)

    def test_router_has_history_endpoint(self) -> None:
        """Test that the router has the history endpoint."""

        class TestModel:
            __name__ = "TestModel"

        capability = HistoryCapability(expose_api=True)
        capability.apply(TestModel)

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
        capability.apply(TestModel)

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
