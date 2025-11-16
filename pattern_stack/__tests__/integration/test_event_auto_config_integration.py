"""Integration tests for event store auto-configuration.

This test suite validates auto-configuration with real database instances
using testcontainers, including memory fallback scenarios and end-to-end
event persistence validation.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from pattern_stack.atoms.shared.events.factory import (
    EventStoreConfig,
    get_event_store,
    reset_event_store,
)
from pattern_stack.atoms.shared.events.types import EventCategory, EventData


@pytest.fixture(autouse=True)
def reset_store():
    """Reset the event store before each test."""
    reset_event_store()
    yield
    reset_event_store()


@pytest.fixture
def sample_event_data():
    """Create sample event data for testing."""
    return EventData(
        event_category=EventCategory.STATE,
        event_type="test.integration",
        entity_type="TestEntity",
        entity_id=uuid4(),
        state_from="pending",
        state_to="active",
        metadata={"test": "integration"},
        user_id=uuid4(),
        timestamp=datetime.now(UTC),
    )


@pytest.mark.integration
@pytest.mark.postgres
class TestDatabaseAutoConfiguration:
    """Test auto-configuration with real database."""

    @pytest.mark.asyncio
    async def test_auto_config_with_real_database(
        self, database_url, db, sample_event_data
    ):
        """Test that auto-configuration works with real database."""
        # Configure with real database URL
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.database import (
            DatabaseEventStore,
        )

        assert isinstance(store, DatabaseEventStore)

        # Verify we can actually use it
        event = await store.emit(sample_event_data)
        assert event is not None
        assert event.id is not None

    @pytest.mark.asyncio
    async def test_auto_config_database_persistence(
        self, database_url, db, sample_event_data
    ):
        """Test that events are actually persisted to database."""
        # Configure with real database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        store = get_event_store()

        # Emit an event
        event = await store.emit(sample_event_data)
        event_id = event.id

        # Query it back
        from pattern_stack.atoms.shared.events.types import EventFilters

        filters = EventFilters(event_type="test.integration")
        events = await store.query(filters=filters)

        # Should find our event
        assert len(events) > 0
        assert any(e.id == event_id for e in events)

    @pytest.mark.asyncio
    async def test_auto_config_database_health_check(self, database_url, db):
        """Test health check with real database."""
        # Configure with real database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        store = get_event_store()

        # Check health
        health = await store.health_check()

        assert health["status"] == "healthy"
        assert "backend" in health
        assert health["backend"] == "database"


@pytest.mark.integration
class TestMemoryFallback:
    """Test memory backend fallback scenarios."""

    @pytest.mark.asyncio
    async def test_memory_backend_auto_config(self, sample_event_data):
        """Test auto-configuration with memory backend."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store, MemoryEventStore)

            # Verify we can use it
            event = await store.emit(sample_event_data)
            assert event is not None
            assert event.id is not None

    @pytest.mark.asyncio
    async def test_memory_backend_no_persistence(self, sample_event_data):
        """Test that memory backend doesn't persist across resets."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Create and emit event
            store1 = get_event_store()
            event = await store1.emit(sample_event_data)
            event_id = event.id

            # Query to verify it exists
            from pattern_stack.atoms.shared.events.types import EventFilters

            filters = EventFilters(event_type="test.integration")
            events = await store1.query(filters=filters)
            assert len(events) > 0
            assert any(e.id == event_id for e in events)

            # Reset store
            reset_event_store()

            # Create new store instance
            store2 = get_event_store()

            # Event should not exist in new instance
            events = await store2.query(filters=filters)
            # Empty or different events
            assert not any(e.id == event_id for e in events)

    @pytest.mark.asyncio
    async def test_memory_backend_health_check(self):
        """Test health check with memory backend."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            # Check health
            health = await store.health_check()

            assert health["status"] == "healthy"
            assert "backend" in health
            assert health["backend"] == "memory"


@pytest.mark.integration
@pytest.mark.postgres
class TestDatabaseToMemorySwitch:
    """Test switching between database and memory backends."""

    @pytest.mark.asyncio
    async def test_switch_from_database_to_memory(
        self, database_url, db, sample_event_data
    ):
        """Test switching from database to memory backend."""
        # Start with database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        db_store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.database import (
            DatabaseEventStore,
        )

        assert isinstance(db_store, DatabaseEventStore)

        # Emit event to database
        db_event = await db_store.emit(sample_event_data)
        db_event_id = db_event.id

        # Switch to memory
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        mem_store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

        assert isinstance(mem_store, MemoryEventStore)

        # Database event should not be in memory store
        from pattern_stack.atoms.shared.events.types import EventFilters

        filters = EventFilters(event_type="test.integration")
        events = await mem_store.query(filters=filters)
        assert not any(e.id == db_event_id for e in events)

    @pytest.mark.asyncio
    async def test_switch_from_memory_to_database(
        self, database_url, db, sample_event_data
    ):
        """Test switching from memory to database backend."""
        # Start with memory
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        mem_store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

        assert isinstance(mem_store, MemoryEventStore)

        # Emit event to memory
        mem_event = await mem_store.emit(sample_event_data)
        mem_event_id = mem_event.id

        # Switch to database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        db_store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.database import (
            DatabaseEventStore,
        )

        assert isinstance(db_store, DatabaseEventStore)

        # Memory event should not be in database
        from pattern_stack.atoms.shared.events.types import EventFilters

        filters = EventFilters(event_type="test.integration")
        events = await db_store.query(filters=filters)
        assert not any(e.id == mem_event_id for e in events)


@pytest.mark.integration
@pytest.mark.postgres
class TestConcurrentDatabaseAccess:
    """Test concurrent access with real database."""

    @pytest.mark.asyncio
    async def test_concurrent_event_emission(self, database_url, db):
        """Test concurrent event emission to database."""
        import asyncio

        # Configure with real database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        store = get_event_store()

        # Create multiple events
        async def emit_event(index: int):
            event_data = EventData(
                event_category=EventCategory.ACTIVITY,
                event_type=f"test.concurrent_{index}",
                entity_type="TestEntity",
                entity_id=uuid4(),
                metadata={"index": index},
                timestamp=datetime.now(UTC),
            )
            return await store.emit(event_data)

        # Emit events concurrently
        tasks = [emit_event(i) for i in range(10)]
        events = await asyncio.gather(*tasks)

        # All should succeed
        assert len(events) == 10
        assert all(e is not None for e in events)
        assert all(e.id is not None for e in events)

        # All IDs should be unique
        event_ids = [e.id for e in events]
        assert len(set(event_ids)) == 10

    @pytest.mark.asyncio
    async def test_concurrent_queries(self, database_url, db, sample_event_data):
        """Test concurrent queries to database."""
        import asyncio

        # Configure with real database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        store = get_event_store()

        # Emit some events first
        for _ in range(5):
            await store.emit(sample_event_data)

        # Query concurrently
        async def query_events():
            from pattern_stack.atoms.shared.events.types import EventFilters

            filters = EventFilters(event_type="test.integration")
            return await store.query(filters=filters)

        tasks = [query_events() for _ in range(10)]
        results = await asyncio.gather(*tasks)

        # All queries should succeed
        assert len(results) == 10
        # All should return the same events
        first_count = len(results[0])
        assert all(len(r) == first_count for r in results)


@pytest.mark.integration
class TestEventStoreConfigHelpers:
    """Test EventStoreConfig helper methods in integration scenarios."""

    @pytest.mark.asyncio
    async def test_configure_for_testing_integration(self, sample_event_data):
        """Test configure_for_testing creates usable memory store."""
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        store = get_event_store()

        # Should be able to emit and query
        event = await store.emit(sample_event_data)
        assert event is not None

        from pattern_stack.atoms.shared.events.types import EventFilters

        filters = EventFilters(event_type="test.integration")
        events = await store.query(filters=filters)
        assert len(events) > 0

    @pytest.mark.asyncio
    @pytest.mark.postgres
    async def test_configure_for_production_integration(
        self, database_url, db, sample_event_data
    ):
        """Test configure_for_production creates usable database store."""
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        store = get_event_store()

        # Should be able to emit and query
        event = await store.emit(sample_event_data)
        assert event is not None

        from pattern_stack.atoms.shared.events.types import EventFilters

        filters = EventFilters(event_type="test.integration")
        events = await store.query(filters=filters)
        assert len(events) > 0


@pytest.mark.integration
@pytest.mark.postgres
class TestAutoConfigCleanup:
    """Test cleanup functionality with auto-configuration."""

    @pytest.mark.asyncio
    async def test_cleanup_with_database_backend(
        self, database_url, db, sample_event_data
    ):
        """Test cleanup works with auto-configured database backend."""
        from pattern_stack.atoms.shared.events.factory import cleanup_expired_events

        # Configure with real database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        store = get_event_store()

        # Emit some events
        await store.emit(sample_event_data)

        # Cleanup should work without error
        # (may not delete anything if events aren't expired)
        count = await cleanup_expired_events()
        assert count >= 0  # Should return a count

    @pytest.mark.asyncio
    async def test_cleanup_with_memory_backend(self, sample_event_data):
        """Test cleanup works with auto-configured memory backend."""
        from pattern_stack.atoms.shared.events.factory import cleanup_expired_events

        # Configure with memory
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        store = get_event_store()

        # Emit some events
        await store.emit(sample_event_data)

        # Cleanup should work without error
        count = await cleanup_expired_events()
        assert count >= 0


@pytest.mark.integration
@pytest.mark.postgres
class TestAutoConfigHealthCheck:
    """Test health check functionality with auto-configuration."""

    @pytest.mark.asyncio
    async def test_health_check_with_database(self, database_url, db):
        """Test health check with auto-configured database backend."""
        from pattern_stack.atoms.shared.events.factory import get_event_store_health

        # Configure with real database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        # Health check should work
        health = await get_event_store_health()
        assert health["status"] == "healthy"
        assert health["backend"] == "database"

    @pytest.mark.asyncio
    async def test_health_check_with_memory(self):
        """Test health check with auto-configured memory backend."""
        from pattern_stack.atoms.shared.events.factory import get_event_store_health

        # Configure with memory
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Health check should work
        health = await get_event_store_health()
        assert health["status"] == "healthy"
        assert health["backend"] == "memory"
