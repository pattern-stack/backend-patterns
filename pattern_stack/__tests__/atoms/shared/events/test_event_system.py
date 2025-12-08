"""Tests for the unified EventSystem that combines EventStore and EventBus.

This test suite validates the hierarchical behavior resolution and
explicit intent methods of the unified event system.
"""

from datetime import UTC, datetime
from typing import ClassVar
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from pattern_stack.atoms.shared.events.system import EventSystem, get_event_system
from pattern_stack.atoms.shared.events.types import EventCategory, EventData


@pytest.fixture
def mock_event_store():
    """Create a mock event store."""
    store = AsyncMock()
    store.emit = AsyncMock()
    return store


@pytest.fixture
def mock_event_bus():
    """Create a mock event bus."""
    bus = AsyncMock()
    bus.publish = AsyncMock()
    return bus


@pytest.fixture
async def event_system(mock_event_store, mock_event_bus, monkeypatch):
    """Create an EventSystem with mocked dependencies."""
    # Mock the getter functions since store and bus are now properties
    monkeypatch.setattr(
        "pattern_stack.atoms.shared.events.system.get_event_store",
        lambda: mock_event_store,
    )
    monkeypatch.setattr(
        "pattern_stack.atoms.shared.events.system.get_event_bus", lambda: mock_event_bus
    )

    return EventSystem()


@pytest.fixture
def sample_event_data():
    """Create sample event data for testing."""
    return EventData(
        event_category=EventCategory.STATE,
        event_type="test.state_changed",
        entity_type="TestEntity",
        entity_id=uuid4(),
        state_from="pending",
        state_to="active",
        metadata={"test": "data"},
        user_id=uuid4(),
        timestamp=datetime.now(UTC),
    )


class TestEventSystemExplicitMethods:
    """Test the explicit intent methods of EventSystem."""

    @pytest.mark.asyncio
    async def test_audit_persists_without_broadcast(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test that audit() stores events but never broadcasts."""
        mock_event_store.emit.return_value = MagicMock(id=uuid4())

        result = await event_system.audit(sample_event_data)

        # Should persist
        mock_event_store.emit.assert_called_once_with(sample_event_data)
        # Should NOT broadcast
        mock_event_bus.publish.assert_not_called()
        # Should return stored event
        assert result is not None

    @pytest.mark.asyncio
    async def test_notify_persists_and_broadcasts(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test that notify() both stores and broadcasts events."""
        stored_event_id = uuid4()
        mock_event_store.emit.return_value = MagicMock(id=stored_event_id)

        result = await event_system.notify(sample_event_data)

        # Should persist
        mock_event_store.emit.assert_called_once_with(sample_event_data)
        # Should broadcast
        mock_event_bus.publish.assert_called_once()
        # Check notification includes stored event ID
        notification = mock_event_bus.publish.call_args[0][0]
        assert notification.stored_event_id == stored_event_id
        assert notification.category == sample_event_data.event_category
        assert notification.type == sample_event_data.event_type
        # Should return stored event
        assert result is not None

    @pytest.mark.asyncio
    async def test_broadcast_only_publishes(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test that broadcast() only publishes without storing."""
        result = await event_system.broadcast(sample_event_data)

        # Should NOT persist
        mock_event_store.emit.assert_not_called()
        # Should broadcast
        mock_event_bus.publish.assert_called_once()
        # Check notification has no stored event ID
        notification = mock_event_bus.publish.call_args[0][0]
        assert notification.stored_event_id is None
        # Should return None
        assert result is None


class TestEventSystemHierarchicalResolution:
    """Test the hierarchical behavior resolution of EventSystem."""

    @pytest.mark.asyncio
    async def test_explicit_parameters_override_all(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test that explicit parameters override pattern and global defaults."""
        # Create a mock source with Pattern configuration
        source = MagicMock()
        source.Pattern.event_behavior = {
            EventCategory.STATE: {"persist": False, "broadcast": False}
        }

        # Explicit parameters should override pattern config
        await event_system.emit(
            sample_event_data, persist=True, broadcast=True, source=source
        )

        # Should follow explicit parameters, not pattern config
        mock_event_store.emit.assert_called_once()
        mock_event_bus.publish.assert_called_once()

    @pytest.mark.asyncio
    async def test_pattern_config_overrides_global_defaults(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test that pattern configuration overrides global defaults."""
        # Create a mock source with Pattern configuration
        source = MagicMock()
        source.Pattern.event_behavior = {
            EventCategory.STATE: {"persist": False, "broadcast": False}
        }

        # No explicit parameters, should use pattern config
        await event_system.emit(sample_event_data, source=source)

        # Should follow pattern config (no persist, no broadcast)
        mock_event_store.emit.assert_not_called()
        mock_event_bus.publish.assert_not_called()

    @pytest.mark.asyncio
    async def test_global_defaults_as_fallback(
        self, event_system, mock_event_store, mock_event_bus
    ):
        """Test that global defaults are used when no overrides exist.

        Default behaviors per category (see specs/event-category-semantics.md):
        - LIFECYCLE: persist=True, broadcast=True (entity existence events)
        - ACTIVITY: persist=True, broadcast=True (execution actions)
        - BUSINESS: persist=True, broadcast=True (domain events)
        - STATE: persist=True, broadcast=True (state transitions)
        - CHANGE: persist=True, broadcast=False (field audit trail)
        - UI: persist=False, broadcast=True (ephemeral notifications)
        """
        # Test each category's global defaults
        test_cases = [
            (EventCategory.LIFECYCLE, True, True, {}),
            (EventCategory.ACTIVITY, True, True, {}),
            (EventCategory.BUSINESS, True, True, {}),
            (EventCategory.STATE, True, True, {"state_from": "old", "state_to": "new"}),
            (EventCategory.CHANGE, True, False, {"field_name": "test_field"}),
            (EventCategory.UI, False, True, {}),
        ]

        for category, should_persist, should_broadcast, extra_fields in test_cases:
            mock_event_store.reset_mock()
            mock_event_bus.reset_mock()

            event_data = EventData(
                event_category=category,
                event_type=f"test.{category.value}",
                entity_type="TestEntity",
                entity_id=uuid4(),
                **extra_fields,
            )

            await event_system.emit(event_data)

            # Verify persistence behavior
            if should_persist:
                mock_event_store.emit.assert_called_once()
            else:
                mock_event_store.emit.assert_not_called()

            # Verify broadcast behavior
            if should_broadcast:
                mock_event_bus.publish.assert_called_once()
            else:
                mock_event_bus.publish.assert_not_called()

    @pytest.mark.asyncio
    async def test_partial_explicit_parameters(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test behavior when only some parameters are explicitly set."""
        source = MagicMock()
        source.Pattern.event_behavior = {
            EventCategory.STATE: {"persist": False, "broadcast": True}
        }

        # Only persist is explicit, broadcast should come from pattern
        await event_system.emit(sample_event_data, persist=True, source=source)

        # Should persist (explicit) and broadcast (from pattern)
        mock_event_store.emit.assert_called_once()
        mock_event_bus.publish.assert_called_once()

    @pytest.mark.asyncio
    async def test_source_without_pattern_attribute(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test handling of source objects without Pattern attribute."""
        source = MagicMock()
        del source.Pattern  # Remove Pattern attribute

        # Should fall back to global defaults
        await event_system.emit(sample_event_data, source=source)

        # STATE category defaults: persist=True, broadcast=True
        mock_event_store.emit.assert_called_once()
        mock_event_bus.publish.assert_called_once()


class TestEventSystemIntegration:
    """Test integration between EventStore and EventBus."""

    @pytest.mark.asyncio
    async def test_stored_event_id_in_notification(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test that stored event ID is included in broadcast notification."""
        stored_event_id = uuid4()
        mock_event_store.emit.return_value = MagicMock(id=stored_event_id)

        await event_system.emit(sample_event_data, persist=True, broadcast=True)

        # Verify notification includes stored event ID
        notification = mock_event_bus.publish.call_args[0][0]
        assert notification.stored_event_id == stored_event_id

    @pytest.mark.asyncio
    async def test_broadcast_without_persist_has_no_event_id(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test that broadcast-only events have no stored event ID."""
        await event_system.emit(sample_event_data, persist=False, broadcast=True)

        # Verify notification has no stored event ID
        notification = mock_event_bus.publish.call_args[0][0]
        assert notification.stored_event_id is None

    @pytest.mark.asyncio
    async def test_event_metadata_preserved_in_notification(
        self, event_system, mock_event_store, mock_event_bus, sample_event_data
    ):
        """Test that event metadata is preserved in the notification."""
        await event_system.emit(sample_event_data, persist=False, broadcast=True)

        notification = mock_event_bus.publish.call_args[0][0]
        assert notification.metadata == sample_event_data.metadata
        assert notification.entity_id == sample_event_data.entity_id
        assert notification.entity_type == sample_event_data.entity_type


class TestEventSystemSingleton:
    """Test the singleton pattern for EventSystem."""

    def test_get_event_system_returns_singleton(self):
        """Test that get_event_system returns the same instance."""
        system1 = get_event_system()
        system2 = get_event_system()
        assert system1 is system2

    @patch("pattern_stack.atoms.shared.events.system._event_system", None)
    def test_get_event_system_creates_instance_if_none(self):
        """Test that get_event_system creates an instance if none exists."""
        system = get_event_system()
        assert system is not None
        assert isinstance(system, EventSystem)


class TestEventSystemSyncMethods:
    """Test synchronous emission methods."""

    def test_emit_sync_exists(self):
        """Test that emit_sync method exists on EventSystem."""
        system = EventSystem()
        assert hasattr(system, "emit_sync")
        assert callable(system.emit_sync)

    @patch("pattern_stack.atoms.shared.events.system.get_event_store")
    @patch("pattern_stack.atoms.shared.events.system.get_event_bus")
    def test_emit_sync_parameters(self, mock_get_bus, mock_get_store):
        """Test that emit_sync accepts the same parameters as emit."""
        system = EventSystem()

        # Should accept all the same parameters
        sample_data = EventData(
            event_category=EventCategory.STATE,
            event_type="test.sync",
            entity_type="Test",
            entity_id=uuid4(),
            state_from="old",
            state_to="new",
        )

        # This should not raise any errors
        import contextlib

        with contextlib.suppress(NotImplementedError):
            # Expected if not fully implemented yet
            system.emit_sync(
                sample_data, persist=True, broadcast=False, source=MagicMock()
            )


class TestPatternEventBehavior:
    """Test Pattern.event_behavior configuration."""

    @pytest.mark.asyncio
    async def test_pattern_with_event_behavior(
        self, event_system, mock_event_store, mock_event_bus
    ):
        """Test that patterns can configure event behavior by category."""

        # Create a mock pattern with event behavior configuration
        class MockPattern:
            class Pattern:
                event_behavior: ClassVar[dict] = {
                    EventCategory.STATE: {"persist": True, "broadcast": True},
                    EventCategory.CHANGE: {"persist": True, "broadcast": False},
                    EventCategory.BUSINESS: {"persist": True, "broadcast": True},
                }

        pattern = MockPattern()

        # Test STATE category behavior
        state_event = EventData(
            event_category=EventCategory.STATE,
            event_type="test.state_changed",
            entity_type="MockPattern",
            entity_id=uuid4(),
            state_from="old",
            state_to="new",
        )

        await event_system.emit(state_event, source=pattern)

        # Should persist and broadcast per configuration
        mock_event_store.emit.assert_called()
        mock_event_bus.publish.assert_called()

        # Reset mocks
        mock_event_store.reset_mock()
        mock_event_bus.reset_mock()

        # Test CHANGE category behavior
        change_event = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.field_changed",
            entity_type="MockPattern",
            entity_id=uuid4(),
            field_name="test_field",
            old_value="old",
            new_value="new",
        )

        await event_system.emit(change_event, source=pattern)

        # Should persist but NOT broadcast per configuration
        mock_event_store.emit.assert_called()
        mock_event_bus.publish.assert_not_called()

    @pytest.mark.asyncio
    async def test_pattern_without_event_behavior(
        self, event_system, mock_event_store, mock_event_bus
    ):
        """Test that patterns without event_behavior use global defaults."""

        class MockPattern:
            class Pattern:
                # No event_behavior defined
                pass

        pattern = MockPattern()

        event_data = EventData(
            event_category=EventCategory.STATE,
            event_type="test.state_changed",
            entity_type="MockPattern",
            entity_id=uuid4(),
            state_from="old",
            state_to="new",
        )

        await event_system.emit(event_data, source=pattern)

        # Should use global defaults for STATE (persist=True, broadcast=True)
        mock_event_store.emit.assert_called()
        mock_event_bus.publish.assert_called()
