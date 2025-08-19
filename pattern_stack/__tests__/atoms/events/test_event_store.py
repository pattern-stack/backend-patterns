"""Tests for event store implementations."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from pattern_stack.atoms.events import (
    EventCategory,
    EventData,
    EventFilters,
    EventStore,
    MemoryEventStore,
)


class TestEventStoreContract:
    """Test that all backends meet the EventStore contract."""

    @pytest.fixture
    def store(self) -> EventStore:
        """Provide an event store instance for testing."""
        return MemoryEventStore(max_events=100)

    @pytest.fixture
    def sample_event(self) -> EventData:
        """Create a sample event for testing."""
        return EventData(
            event_category=EventCategory.CHANGE,
            event_type="user.email.changed",
            entity_type="User",
            entity_id=uuid4(),
            field_name="email",
            old_value="old@example.com",
            new_value="new@example.com",
            user_id=uuid4(),
            metadata={"source": "api"},
        )

    @pytest.mark.asyncio
    async def test_emit_single_event(self, store: EventStore, sample_event: EventData):
        """Test emitting a single event."""
        event = await store.emit(sample_event)

        assert event is not None
        assert event.id is not None
        assert event.event_type == sample_event.event_type
        assert event.entity_type == sample_event.entity_type
        assert event.entity_id == sample_event.entity_id
        assert event.field_name == sample_event.field_name
        assert event.old_value == sample_event.old_value
        assert event.new_value == sample_event.new_value

    @pytest.mark.asyncio
    async def test_emit_batch(self, store: EventStore):
        """Test emitting multiple events in batch."""
        events_data = [
            EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"test.event.{i}",
                entity_type="TestEntity",
                entity_id=uuid4(),
                metadata={"index": i},
            )
            for i in range(5)
        ]

        events = await store.emit_batch(events_data)

        assert len(events) == 5
        for i, event in enumerate(events):
            assert event.event_type == f"test.event.{i}"
            assert event.metadata["index"] == i

    @pytest.mark.asyncio
    async def test_get_by_id(self, store: EventStore, sample_event: EventData):
        """Test retrieving event by ID."""
        emitted = await store.emit(sample_event)

        retrieved = await store.get_by_id(emitted.id)

        assert retrieved is not None
        assert retrieved.id == emitted.id
        assert retrieved.event_type == emitted.event_type

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, store: EventStore):
        """Test retrieving non-existent event."""
        result = await store.get_by_id(uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_ids(self, store: EventStore):
        """Test retrieving multiple events by IDs."""
        # Emit several events
        events = []
        for i in range(3):
            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"test.{i}",
                entity_type="Test",
                entity_id=uuid4(),
            )
            event = await store.emit(event_data)
            events.append(event)

        # Get by IDs
        ids = [e.id for e in events]
        retrieved = await store.get_by_ids(ids)

        assert len(retrieved) == 3
        retrieved_ids = {e.id for e in retrieved}
        assert retrieved_ids == set(ids)

    @pytest.mark.asyncio
    async def test_query_by_category(self, store: EventStore):
        """Test querying events by category."""
        entity_id = uuid4()

        # Emit events of different categories
        await store.emit(
            EventData(
                event_category=EventCategory.CHANGE,
                event_type="field.changed",
                entity_type="Test",
                entity_id=entity_id,
                field_name="name",
                old_value="old",
                new_value="new",
            )
        )

        await store.emit(
            EventData(
                event_category=EventCategory.STATE,
                event_type="state.changed",
                entity_type="Test",
                entity_id=entity_id,
                state_from="pending",
                state_to="active",
            )
        )

        await store.emit(
            EventData(
                event_category=EventCategory.BUSINESS,
                event_type="business.event",
                entity_type="Test",
                entity_id=entity_id,
            )
        )

        # Query change events
        changes = await store.query(EventFilters(event_category=EventCategory.CHANGE))
        assert len(changes) == 1
        assert changes[0].event_category == EventCategory.CHANGE.value

        # Query state events
        states = await store.query(EventFilters(event_category=EventCategory.STATE))
        assert len(states) == 1
        assert states[0].event_category == EventCategory.STATE.value

    @pytest.mark.asyncio
    async def test_query_by_entity(self, store: EventStore):
        """Test querying events by entity."""
        entity_id1 = uuid4()
        entity_id2 = uuid4()

        # Emit events for different entities
        await store.emit(
            EventData(
                event_category=EventCategory.BUSINESS,
                event_type="test.1",
                entity_type="User",
                entity_id=entity_id1,
            )
        )

        await store.emit(
            EventData(
                event_category=EventCategory.BUSINESS,
                event_type="test.2",
                entity_type="User",
                entity_id=entity_id2,
            )
        )

        await store.emit(
            EventData(
                event_category=EventCategory.BUSINESS,
                event_type="test.3",
                entity_type="Order",
                entity_id=entity_id1,
            )
        )

        # Query by entity type
        user_events = await store.query(EventFilters(entity_type="User"))
        assert len(user_events) == 2

        # Query by entity ID
        entity1_events = await store.query(EventFilters(entity_id=entity_id1))
        assert len(entity1_events) == 2

    @pytest.mark.asyncio
    async def test_query_with_pagination(self, store: EventStore):
        """Test query pagination."""
        entity_id = uuid4()

        # Emit 10 events
        for i in range(10):
            await store.emit(
                EventData(
                    event_category=EventCategory.BUSINESS,
                    event_type=f"test.{i}",
                    entity_type="Test",
                    entity_id=entity_id,
                )
            )

        # Query with limit
        page1 = await store.query(EventFilters(entity_id=entity_id, limit=5, offset=0))
        assert len(page1) == 5

        # Query next page
        page2 = await store.query(EventFilters(entity_id=entity_id, limit=5, offset=5))
        assert len(page2) == 5

        # Ensure no overlap
        page1_ids = {e.id for e in page1}
        page2_ids = {e.id for e in page2}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_query_with_time_filters(self, store: EventStore):
        """Test querying with timestamp filters."""
        entity_id = uuid4()
        now = datetime.now(UTC)

        # Emit event with specific timestamp
        event_data = EventData(
            event_category=EventCategory.BUSINESS,
            event_type="test.timed",
            entity_type="Test",
            entity_id=entity_id,
            timestamp=now,
        )
        await store.emit(event_data)

        # Query events after a time
        future_events = await store.query(
            EventFilters(timestamp_from=now + timedelta(hours=1))
        )
        assert len(future_events) == 0

        # Query events before a time
        past_events = await store.query(
            EventFilters(timestamp_to=now + timedelta(hours=1))
        )
        assert len(past_events) >= 1

    @pytest.mark.asyncio
    async def test_count_events(self, store: EventStore):
        """Test counting events."""
        entity_id = uuid4()

        # Initially empty
        count = await store.count()
        initial_count = count

        # Emit some events
        for i in range(3):
            await store.emit(
                EventData(
                    event_category=EventCategory.BUSINESS,
                    event_type=f"test.{i}",
                    entity_type="Test",
                    entity_id=entity_id,
                )
            )

        # Count all events
        total = await store.count()
        assert total == initial_count + 3

        # Count with filter
        filtered = await store.count(EventFilters(entity_id=entity_id))
        assert filtered == 3

    @pytest.mark.asyncio
    async def test_get_stats(self, store: EventStore):
        """Test getting event statistics."""
        # Emit various events
        for i in range(2):
            # Change event
            await store.emit(
                EventData(
                    event_category=EventCategory.CHANGE,
                    event_type=f"change.{i}",
                    entity_type="Test",
                    entity_id=uuid4(),
                    field_name=f"field_{i}",
                    old_value=f"old_{i}",
                    new_value=f"new_{i}",
                )
            )

            # State event
            await store.emit(
                EventData(
                    event_category=EventCategory.STATE,
                    event_type=f"state.{i}",
                    entity_type="Test",
                    entity_id=uuid4(),
                    state_from=f"state_{i}",
                    state_to=f"state_{i + 1}",
                )
            )

            # Business event
            await store.emit(
                EventData(
                    event_category=EventCategory.BUSINESS,
                    event_type=f"business.{i}",
                    entity_type="Test",
                    entity_id=uuid4(),
                )
            )

        stats = await store.get_stats()

        assert stats.total_count >= 6
        assert len(stats.counts_by_category) >= 3
        assert stats.oldest_event is not None
        assert stats.newest_event is not None

    @pytest.mark.asyncio
    async def test_cleanup_expired(self, store: EventStore):
        """Test cleaning up expired events."""
        now = datetime.now(UTC)

        # Emit event that expires in the past
        expired_event = EventData(
            event_category=EventCategory.BUSINESS,
            event_type="test.expired",
            entity_type="Test",
            entity_id=uuid4(),
            expires_at=now - timedelta(hours=1),
        )
        await store.emit(expired_event)

        # Emit event that expires in the future
        future_event = EventData(
            event_category=EventCategory.BUSINESS,
            event_type="test.future",
            entity_type="Test",
            entity_id=uuid4(),
            expires_at=now + timedelta(hours=1),
        )
        await store.emit(future_event)

        # Cleanup expired
        cleaned = await store.cleanup()
        assert cleaned >= 1

        # Verify expired event is gone
        remaining = await store.query(EventFilters(event_type="test.expired"))
        assert len(remaining) == 0

        # Verify future event still exists
        remaining = await store.query(EventFilters(event_type="test.future"))
        assert len(remaining) == 1

    @pytest.mark.asyncio
    async def test_delete_by_entity(self, store: EventStore):
        """Test deleting all events for an entity."""
        entity_id = uuid4()
        other_id = uuid4()

        # Emit events for target entity
        for i in range(3):
            await store.emit(
                EventData(
                    event_category=EventCategory.BUSINESS,
                    event_type=f"test.{i}",
                    entity_type="User",
                    entity_id=entity_id,
                )
            )

        # Emit event for different entity
        await store.emit(
            EventData(
                event_category=EventCategory.BUSINESS,
                event_type="test.other",
                entity_type="User",
                entity_id=other_id,
            )
        )

        # Delete target entity events
        deleted = await store.delete_by_entity("User", entity_id)
        assert deleted == 3

        # Verify they're gone
        remaining = await store.query(EventFilters(entity_id=entity_id))
        assert len(remaining) == 0

        # Verify other entity still has events
        remaining = await store.query(EventFilters(entity_id=other_id))
        assert len(remaining) == 1

    @pytest.mark.asyncio
    async def test_clear_all(self, store: EventStore):
        """Test clearing all events."""
        # Emit some events
        for i in range(5):
            await store.emit(
                EventData(
                    event_category=EventCategory.BUSINESS,
                    event_type=f"test.{i}",
                    entity_type="Test",
                    entity_id=uuid4(),
                )
            )

        # Clear all
        await store.clear()

        # Verify empty
        count = await store.count()
        assert count == 0

    @pytest.mark.asyncio
    async def test_health_check(self, store: EventStore):
        """Test health check."""
        health = await store.health_check()

        assert "status" in health
        assert health["status"] in ["healthy", "unhealthy"]
        assert "backend" in health
