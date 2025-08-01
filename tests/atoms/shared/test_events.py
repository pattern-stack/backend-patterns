"""Tests for the global event bus system."""

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from pattern_stack.atoms.shared.events import (
    Event,
    EventBus,
    EventTypes,
    get_event_bus,
    reset_events,
    setup_events,
)


@pytest.mark.unit
class TestEvent:
    """Test the Event dataclass."""

    def test_event_creation_with_defaults(self):
        """Test event creation with default timestamp."""
        event_data = {"user_id": 123, "name": "test"}
        event = Event(type="user.created", data=event_data)

        assert event.type == "user.created"
        assert event.data == event_data
        assert isinstance(event.timestamp, datetime)

    def test_event_creation_with_custom_timestamp(self):
        """Test event creation with custom timestamp."""
        custom_time = datetime(2023, 1, 1, 12, 0, 0, tzinfo=UTC)
        event = Event(type="user.updated", data={"user_id": 456}, timestamp=custom_time)

        assert event.timestamp == custom_time


@pytest.mark.unit
class TestEventBus:
    """Test the EventBus class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.bus = EventBus()

    def test_subscribe_sync_handler(self):
        """Test subscribing a synchronous handler."""
        handler = MagicMock()

        self.bus.subscribe("test.event", handler)

        assert self.bus.get_handler_count("test.event") == 1
        assert "test.event" in self.bus.get_event_types()

    def test_subscribe_async_handler(self):
        """Test subscribing an asynchronous handler."""

        async def async_handler(event: Event) -> None:
            pass

        self.bus.subscribe("test.event", async_handler)

        assert self.bus.get_handler_count("test.event") == 1
        assert "test.event" in self.bus.get_event_types()

    def test_subscribe_multiple_handlers(self):
        """Test subscribing multiple handlers to the same event."""
        sync_handler = MagicMock()

        async def async_handler(event: Event) -> None:
            pass

        self.bus.subscribe("test.event", sync_handler)
        self.bus.subscribe("test.event", async_handler)

        assert self.bus.get_handler_count("test.event") == 2

    async def test_publish_to_sync_handler(self):
        """Test publishing to synchronous handlers."""
        handler = MagicMock()
        self.bus.subscribe("test.event", handler)

        await self.bus.publish("test.event", {"key": "value"})

        handler.assert_called_once()
        event_arg = handler.call_args[0][0]
        assert isinstance(event_arg, Event)
        assert event_arg.type == "test.event"
        assert event_arg.data == {"key": "value"}

    async def test_publish_to_async_handler(self):
        """Test publishing to asynchronous handlers."""
        handler = AsyncMock()
        self.bus.subscribe("test.event", handler)

        await self.bus.publish("test.event", {"key": "value"})

        handler.assert_called_once()
        event_arg = handler.call_args[0][0]
        assert isinstance(event_arg, Event)
        assert event_arg.type == "test.event"
        assert event_arg.data == {"key": "value"}

    async def test_publish_to_multiple_handlers(self):
        """Test publishing to multiple handlers."""
        sync_handler = MagicMock()
        async_handler = AsyncMock()

        self.bus.subscribe("test.event", sync_handler)
        self.bus.subscribe("test.event", async_handler)

        await self.bus.publish("test.event", {"key": "value"})

        sync_handler.assert_called_once()
        async_handler.assert_called_once()

    async def test_publish_no_handlers(self):
        """Test publishing when no handlers are registered."""
        # Should not raise an exception
        await self.bus.publish("nonexistent.event", {"key": "value"})

    async def test_error_handling_sync_handler(self, caplog):
        """Test error handling in synchronous handlers."""

        def failing_handler(event: Event) -> None:
            raise ValueError("Test error")

        working_handler = MagicMock()

        self.bus.subscribe("test.event", failing_handler)
        self.bus.subscribe("test.event", working_handler)

        await self.bus.publish("test.event", {"key": "value"})

        # Working handler should still be called
        working_handler.assert_called_once()

        # Error should be logged
        assert "Sync handler error for test.event" in caplog.text
        assert "Test error" in caplog.text

    async def test_error_handling_async_handler(self, caplog):
        """Test error handling in asynchronous handlers."""

        async def failing_handler(event: Event) -> None:
            raise ValueError("Test async error")

        working_handler = AsyncMock()

        self.bus.subscribe("test.event", failing_handler)
        self.bus.subscribe("test.event", working_handler)

        await self.bus.publish("test.event", {"key": "value"})

        # Working handler should still be called
        working_handler.assert_called_once()

        # Error should be logged
        assert "Async handler error for test.event" in caplog.text
        assert "Test async error" in caplog.text

    def test_unsubscribe_sync_handler(self):
        """Test unsubscribing a synchronous handler."""
        handler = MagicMock()

        self.bus.subscribe("test.event", handler)
        assert self.bus.get_handler_count("test.event") == 1

        self.bus.unsubscribe("test.event", handler)
        assert self.bus.get_handler_count("test.event") == 0

    def test_unsubscribe_async_handler(self):
        """Test unsubscribing an asynchronous handler."""

        async def async_handler(event: Event) -> None:
            pass

        self.bus.subscribe("test.event", async_handler)
        assert self.bus.get_handler_count("test.event") == 1

        self.bus.unsubscribe("test.event", async_handler)
        assert self.bus.get_handler_count("test.event") == 0

    def test_unsubscribe_nonexistent_handler(self):
        """Test unsubscribing a handler that wasn't registered."""
        handler = MagicMock()

        # Should not raise an exception
        self.bus.unsubscribe("test.event", handler)
        assert self.bus.get_handler_count("test.event") == 0

    def test_get_event_types_empty(self):
        """Test get_event_types when no handlers are registered."""
        assert self.bus.get_event_types() == set()

    def test_get_event_types_with_handlers(self):
        """Test get_event_types with registered handlers."""
        sync_handler = MagicMock()

        async def async_handler(event: Event) -> None:
            pass

        self.bus.subscribe("event.one", sync_handler)
        self.bus.subscribe("event.two", async_handler)

        event_types = self.bus.get_event_types()
        assert event_types == {"event.one", "event.two"}

    def test_get_handler_count_nonexistent(self):
        """Test get_handler_count for nonexistent event type."""
        assert self.bus.get_handler_count("nonexistent.event") == 0


@pytest.mark.unit
class TestGlobalEventBus:
    """Test the global event bus functions."""

    def setup_method(self):
        """Reset global state before each test."""
        reset_events()

    def teardown_method(self):
        """Clean up global state after each test."""
        reset_events()

    def test_setup_events(self):
        """Test setting up the global event bus."""
        setup_events()

        bus = get_event_bus()
        assert isinstance(bus, EventBus)

    def test_get_event_bus_not_initialized(self):
        """Test getting event bus when not initialized."""
        with pytest.raises(RuntimeError, match="Event bus not initialized"):
            get_event_bus()

    def test_setup_events_twice(self):
        """Test calling setup_events multiple times."""
        setup_events()
        bus1 = get_event_bus()

        setup_events()
        bus2 = get_event_bus()

        # Should be different instances
        assert bus1 is not bus2

    def test_reset_events(self):
        """Test resetting the global event bus."""
        setup_events()
        get_event_bus()  # Should not raise

        reset_events()

        with pytest.raises(RuntimeError):
            get_event_bus()


@pytest.mark.unit
class TestEventTypes:
    """Test the EventTypes constants."""

    def test_event_type_constants(self):
        """Test that event type constants are properly defined."""
        assert EventTypes.USER_CREATED == "user.created"
        assert EventTypes.USER_UPDATED == "user.updated"
        assert EventTypes.USER_DELETED == "user.deleted"
        assert EventTypes.USER_STATUS_CHANGED == "user.status_changed"

        assert EventTypes.PLAYER_CREATED == "player.created"
        assert EventTypes.PLAYER_UPDATED == "player.updated"
        assert EventTypes.PLAYER_DELETED == "player.deleted"
        assert EventTypes.PLAYER_STATUS_CHANGED == "player.status_changed"

        assert EventTypes.TEAM_CREATED == "team.created"
        assert EventTypes.TEAM_UPDATED == "team.updated"
        assert EventTypes.TEAM_DELETED == "team.deleted"

        assert EventTypes.GAME_CREATED == "game.created"
        assert EventTypes.GAME_UPDATED == "game.updated"
        assert EventTypes.GAME_COMPLETED == "game.completed"

        assert EventTypes.SYNC_STARTED == "sync.started"
        assert EventTypes.SYNC_COMPLETED == "sync.completed"
        assert EventTypes.SYNC_FAILED == "sync.failed"

        assert EventTypes.CACHE_INVALIDATED == "cache.invalidated"
        assert EventTypes.CACHE_REFRESHED == "cache.refreshed"


@pytest.mark.integration
class TestEventBusIntegration:
    """Integration tests for the event bus system."""

    def setup_method(self):
        """Set up test fixtures."""
        reset_events()
        setup_events()
        self.bus = get_event_bus()
        self.results = []

    def teardown_method(self):
        """Clean up after each test."""
        reset_events()

    def test_real_world_scenario(self):
        """Test a real-world scenario with multiple handlers."""

        # Simulate cache invalidation handler
        def invalidate_cache(event: Event) -> None:
            self.results.append(f"cache_invalidated:{event.data['entity_id']}")

        # Simulate audit logging handler
        def audit_log(event: Event) -> None:
            self.results.append(f"audit_logged:{event.data['action']}")

        # Simulate search indexing handler
        async def update_search_index(event: Event) -> None:
            self.results.append(f"search_updated:{event.data['entity_id']}")

        # Subscribe handlers
        self.bus.subscribe(EventTypes.USER_UPDATED, invalidate_cache)
        self.bus.subscribe(EventTypes.USER_UPDATED, audit_log)
        self.bus.subscribe(EventTypes.USER_UPDATED, update_search_index)

    async def test_publish_with_real_handlers(self):
        """Test publishing with realistic handlers."""

        def cache_handler(event: Event) -> None:
            self.results.append("cache_cleared")

        async def search_handler(event: Event) -> None:
            await asyncio.sleep(0.001)  # Simulate async work
            self.results.append("search_indexed")

        self.bus.subscribe("user.created", cache_handler)
        self.bus.subscribe("user.created", search_handler)

        await self.bus.publish("user.created", {"user_id": 123})

        assert "cache_cleared" in self.results
        assert "search_indexed" in self.results

    async def test_concurrent_publishing(self):
        """Test concurrent event publishing."""

        async def slow_handler(event: Event) -> None:
            await asyncio.sleep(0.01)
            self.results.append(f"processed:{event.data['id']}")

        self.bus.subscribe("test.event", slow_handler)

        # Publish events concurrently
        tasks = [self.bus.publish("test.event", {"id": i}) for i in range(5)]

        await asyncio.gather(*tasks)

        # All events should be processed
        assert len(self.results) == 5
        for i in range(5):
            assert f"processed:{i}" in self.results
