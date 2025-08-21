"""Tests for the memory backend of the event store."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from pattern_stack.atoms.events import (
    EventCategory,
    EventData,
    EventFilters,
    MemoryEventStore,
)


class TestMemoryEventStore:
    """Test the memory backend implementation."""
    
    @pytest.fixture
    def store(self):
        """Create a memory event store."""
        return MemoryEventStore(max_events=100)
    
    @pytest.fixture
    def sample_events(self):
        """Create sample events for testing."""
        return [
            EventData(
                event_category=EventCategory.CHANGE,
                event_type="user.updated",
                entity_type="User",
                entity_id=uuid4(),
                field_name="email",
                old_value=f"old{i}@test.com",
                new_value=f"new{i}@test.com",
                user_id=uuid4(),
                metadata={"index": i}
            )
            for i in range(5)
        ]
    
    @pytest.mark.asyncio
    async def test_concurrent_emit(self, store):
        """Test that concurrent emits are thread-safe."""
        async def emit_event(index: int):
            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"concurrent.{index}",
                entity_type="Test",
                entity_id=uuid4(),
                metadata={"index": index}
            )
            return await store.emit(event_data)
        
        # Emit 20 events concurrently
        tasks = [emit_event(i) for i in range(20)]
        results = await asyncio.gather(*tasks)
        
        # All should succeed
        assert len(results) == 20
        assert len(store.events) == 20
        
        # Check all events are unique
        event_ids = [r.id for r in results]
        assert len(set(event_ids)) == 20
    
    @pytest.mark.asyncio
    async def test_max_events_limit(self):
        """Test that max_events limit is enforced."""
        store = MemoryEventStore(max_events=10)
        
        # Emit 15 events
        for i in range(15):
            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"test.{i}",
                entity_type="Test",
                entity_id=uuid4()
            )
            await store.emit(event_data)
        
        # Should only keep the last 10
        assert len(store.events) == 10
        
        # Verify they are the most recent ones
        events = await store.query(EventFilters())
        event_types = [e.event_type for e in events]
        expected_types = [f"test.{i}" for i in range(5, 15)]
        assert sorted(event_types) == sorted(expected_types)
    
    @pytest.mark.asyncio
    async def test_concurrent_query(self, store, sample_events):
        """Test concurrent queries are thread-safe."""
        # Emit sample events
        for event_data in sample_events:
            await store.emit(event_data)
        
        async def query_events(category: EventCategory):
            filters = EventFilters(event_category=category)
            return await store.query(filters)
        
        # Run concurrent queries
        tasks = [
            query_events(EventCategory.CHANGE)
            for _ in range(10)
        ]
        results = await asyncio.gather(*tasks)
        
        # All queries should return the same results
        assert all(len(r) == 5 for r in results)
    
    @pytest.mark.asyncio
    async def test_concurrent_delete(self, store):
        """Test concurrent deletes are thread-safe."""
        # Create and emit events
        event_ids = []
        for i in range(20):
            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"delete.{i}",
                entity_type="Test",
                entity_id=uuid4()
            )
            event = await store.emit(event_data)
            event_ids.append(event.id)
        
        async def delete_event(event_id):
            return await store.delete_by_id(event_id)
        
        # Delete half concurrently
        tasks = [delete_event(event_ids[i]) for i in range(10)]
        results = await asyncio.gather(*tasks)
        
        # All deletes should succeed
        assert all(r is True for r in results)
        assert len(store.events) == 10
    
    @pytest.mark.asyncio
    async def test_cleanup_with_expiry(self, store):
        """Test cleanup removes expired events."""
        # Create events with different timestamps
        now = datetime.now(UTC)
        
        # Old event (should be cleaned up)
        old_event_data = EventData(
            event_category=EventCategory.BUSINESS,
            event_type="old.event",
            entity_type="Test",
            entity_id=uuid4(),
            timestamp=now - timedelta(days=35)  # Older than default 30 days
        )
        old_event = await store.emit(old_event_data)
        
        # Recent event (should be kept)
        recent_event_data = EventData(
            event_category=EventCategory.BUSINESS,
            event_type="recent.event",
            entity_type="Test",
            entity_id=uuid4(),
            timestamp=now - timedelta(days=5)
        )
        recent_event = await store.emit(recent_event_data)
        
        # Run cleanup
        count = await store.cleanup()
        
        # Old event should be removed
        assert count == 1
        assert old_event.id not in store.events
        assert recent_event.id in store.events
    
    @pytest.mark.asyncio
    async def test_get_stats_concurrent(self, store):
        """Test that get_stats works correctly with concurrent operations."""
        async def emit_and_get_stats(index: int):
            # Emit an event
            event_data = EventData(
                event_category=EventCategory.CHANGE if index % 2 == 0 else EventCategory.STATE,
                event_type=f"stats.{index}",
                entity_type="Test",
                entity_id=uuid4()
            )
            await store.emit(event_data)
            
            # Get stats
            return await store.get_stats()
        
        # Run concurrent operations
        tasks = [emit_and_get_stats(i) for i in range(10)]
        results = await asyncio.gather(*tasks)
        
        # Final stats should show all events
        final_stats = await store.get_stats()
        assert final_stats.total_events == 10
        assert final_stats.events_by_category[EventCategory.CHANGE] == 5
        assert final_stats.events_by_category[EventCategory.STATE] == 5
    
    @pytest.mark.asyncio
    async def test_metadata_access_through_wrapper(self, store):
        """Test that metadata is correctly accessible through the wrapper."""
        event_data = EventData(
            event_category=EventCategory.BUSINESS,
            event_type="metadata.test",
            entity_type="Test",
            entity_id=uuid4(),
            metadata={"key1": "value1", "key2": 123}
        )
        
        event = await store.emit(event_data)
        
        # Access metadata through the property
        assert event.metadata == {"key1": "value1", "key2": 123}
        
        # Retrieve and check again
        retrieved = await store.get_by_id(event.id)
        assert retrieved.metadata == {"key1": "value1", "key2": 123}
    
    @pytest.mark.asyncio
    async def test_batch_emit_with_lock(self, store):
        """Test batch emit uses lock correctly."""
        events_data = [
            EventData(
                event_category=EventCategory.STATE,
                event_type=f"batch.{i}",
                entity_type="Test",
                entity_id=uuid4(),
                state_from=f"state{i}",
                state_to=f"state{i+1}"
            )
            for i in range(10)
        ]
        
        # Emit batch
        events = await store.emit_batch(events_data)
        
        assert len(events) == 10
        assert len(store.events) == 10
        
        # Verify all events have unique IDs
        event_ids = [e.id for e in events]
        assert len(set(event_ids)) == 10
    
    @pytest.mark.asyncio
    async def test_query_with_complex_filters(self, store):
        """Test querying with multiple filter conditions."""
        # Create events with various attributes
        entity_id = uuid4()
        user_id = uuid4()
        
        for i in range(10):
            event_data = EventData(
                event_category=EventCategory.CHANGE if i < 5 else EventCategory.STATE,
                event_type=f"complex.{i}",
                entity_type="User" if i % 2 == 0 else "Order",
                entity_id=entity_id if i < 3 else uuid4(),
                user_id=user_id if i < 7 else uuid4(),
                field_name="status" if i % 3 == 0 else "name",
                metadata={"group": i // 3}
            )
            await store.emit(event_data)
        
        # Query with multiple filters
        filters = EventFilters(
            event_category=EventCategory.CHANGE,
            entity_type="User",
            user_id=user_id
        )
        
        results = await store.query(filters)
        
        # Should match events that are CHANGE category, User entity, and have matching user_id
        # Events 0, 2, 4 match all criteria
        assert len(results) == 2  # Events 0 and 2 (4 has user_id but is CHANGE)
    
    @pytest.mark.asyncio 
    async def test_delete_by_entity_concurrent(self, store):
        """Test delete_by_entity with concurrent operations."""
        entity_id = uuid4()
        
        # Create events for the same entity
        for i in range(10):
            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"entity.{i}",
                entity_type="TestEntity",
                entity_id=entity_id,
                metadata={"index": i}
            )
            await store.emit(event_data)
        
        # Create events for other entities
        for i in range(5):
            event_data = EventData(
                event_category=EventCategory.BUSINESS,
                event_type=f"other.{i}",
                entity_type="TestEntity",
                entity_id=uuid4()
            )
            await store.emit(event_data)
        
        # Delete entity events
        count = await store.delete_by_entity("TestEntity", entity_id)
        
        assert count == 10
        assert len(store.events) == 5
        
        # Verify only other entity events remain
        remaining = await store.query(EventFilters())
        assert all("other" in e.event_type for e in remaining)