"""Tests specifically for the database backend of the event store."""

import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.events import EventCategory, EventData, EventFilters
from pattern_stack.atoms.events.backends.database import DatabaseEventStore
from pattern_stack.atoms.events.models import SystemEvent


@pytest.fixture
def mock_session():
    """Create a mock async session."""
    session = AsyncMock(spec=AsyncSession)
    return session


@pytest.fixture
def mock_session_factory(mock_session):
    """Create a mock session factory that returns an async context manager."""
    
    class MockSessionFactory:
        def __call__(self):
            return self
        
        async def __aenter__(self):
            return mock_session
        
        async def __aexit__(self, *args):
            pass
    
    return MockSessionFactory()


@pytest.fixture
def db_store(mock_session_factory):
    """Create a database event store with mocked session."""
    return DatabaseEventStore(
        session_factory=lambda: mock_session_factory,
        publish_to_bus=False
    )


@pytest.fixture
def db_store_with_bus(mock_session_factory):
    """Create a database event store with EventBus integration."""
    with patch('pattern_stack.atoms.events.backends.database.get_event_bus') as mock_get_bus:
        mock_bus = AsyncMock()
        mock_get_bus.return_value = mock_bus
        store = DatabaseEventStore(
            session_factory=lambda: mock_session_factory,
            publish_to_bus=True
        )
        store._mock_bus = mock_bus  # Store reference for testing
        return store


class TestDatabaseEventStore:
    """Test the database backend implementation."""
    
    @pytest.mark.asyncio
    async def test_emit_single_event(self, db_store, mock_session):
        """Test emitting a single event to database."""
        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="user.updated",
            entity_type="User",
            entity_id=uuid4(),
            field_name="email",
            old_value="old@test.com",
            new_value="new@test.com"
        )
        
        # Mock the database operations
        mock_event = MagicMock(spec=SystemEvent)
        mock_event.id = uuid4()
        mock_event.event_type = event_data.event_type
        mock_event.entity_type = event_data.entity_type
        mock_event.entity_id = event_data.entity_id
        mock_event.to_dict.return_value = event_data.to_dict()
        
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Patch SystemEvent creation
        with patch('pattern_stack.atoms.events.backends.database.SystemEvent') as mock_model:
            mock_model.return_value = mock_event
            
            result = await db_store.emit(event_data)
            
            # Verify database operations
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()
            mock_session.refresh.assert_called_once_with(mock_event)
            
            assert result == mock_event
    
    @pytest.mark.asyncio
    async def test_emit_with_eventbus(self, db_store_with_bus, mock_session):
        """Test that events are published to EventBus."""
        event_data = EventData(
            event_category=EventCategory.BUSINESS,
            event_type="order.created",
            entity_type="Order",
            entity_id=uuid4()
        )
        
        mock_event = MagicMock(spec=SystemEvent)
        mock_event.to_dict.return_value = event_data.to_dict()
        
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        with patch('pattern_stack.atoms.events.backends.database.SystemEvent') as mock_model:
            mock_model.return_value = mock_event
            
            await db_store_with_bus.emit(event_data)
            
            # Verify EventBus was called
            db_store_with_bus._mock_bus.publish.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_emit_batch(self, db_store, mock_session):
        """Test emitting multiple events in batch."""
        events_data = [
            EventData(
                event_category=EventCategory.STATE,
                event_type=f"state.transition.{i}",
                entity_type="Process",
                entity_id=uuid4(),
                state_from=f"state_{i}",
                state_to=f"state_{i+1}"
            )
            for i in range(5)
        ]
        
        mock_events = []
        for event_data in events_data:
            mock_event = MagicMock(spec=SystemEvent)
            mock_event.id = uuid4()
            mock_event.event_type = event_data.event_type
            mock_event.to_dict.return_value = event_data.to_dict()
            mock_events.append(mock_event)
        
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        with patch('pattern_stack.atoms.events.backends.database.SystemEvent') as mock_model:
            mock_model.side_effect = mock_events
            
            results = await db_store.emit_batch(events_data)
            
            # Verify all events were added
            assert mock_session.add.call_count == 5
            assert mock_session.commit.call_count == 1
            assert mock_session.refresh.call_count == 5
            assert len(results) == 5
    
    @pytest.mark.asyncio
    async def test_emit_batch_empty(self, db_store):
        """Test emitting empty batch."""
        results = await db_store.emit_batch([])
        assert results == []
    
    @pytest.mark.asyncio
    async def test_query_with_filters(self, db_store, mock_session):
        """Test querying events with various filters."""
        filters = EventFilters(
            event_category=EventCategory.CHANGE,
            event_type="user.updated",
            entity_type="User",
            entity_id=uuid4(),
            user_id=uuid4(),
            field_name="email",
            timestamp_from=datetime.now(UTC) - timedelta(days=1),
            timestamp_to=datetime.now(UTC),
            limit=10,
            offset=0
        )
        
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        results = await db_store.query(filters)
        
        # Verify query was executed
        mock_session.execute.assert_called_once()
        assert results == []
    
    @pytest.mark.asyncio
    async def test_query_with_metadata_filters(self, db_store, mock_session):
        """Test querying with metadata filters."""
        filters = EventFilters(
            metadata_filters={"key": "value", "source": "api"}
        )
        
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        results = await db_store.query(filters)
        
        mock_session.execute.assert_called_once()
        assert results == []
    
    @pytest.mark.asyncio
    async def test_get_by_id(self, db_store, mock_session):
        """Test getting event by ID."""
        event_id = uuid4()
        mock_event = MagicMock(spec=SystemEvent)
        
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_event
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        result = await db_store.get_by_id(event_id)
        
        mock_session.execute.assert_called_once()
        assert result == mock_event
    
    @pytest.mark.asyncio
    async def test_get_by_ids(self, db_store, mock_session):
        """Test getting multiple events by IDs."""
        event_ids = [uuid4() for _ in range(3)]
        mock_events = [MagicMock(spec=SystemEvent) for _ in range(3)]
        
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_events
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        results = await db_store.get_by_ids(event_ids)
        
        mock_session.execute.assert_called_once()
        assert results == mock_events
    
    @pytest.mark.asyncio
    async def test_get_by_ids_empty(self, db_store):
        """Test getting events with empty ID list."""
        results = await db_store.get_by_ids([])
        assert results == []
    
    @pytest.mark.asyncio
    async def test_count(self, db_store, mock_session):
        """Test counting events."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 42
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        count = await db_store.count()
        
        mock_session.execute.assert_called_once()
        assert count == 42
    
    @pytest.mark.asyncio
    async def test_count_with_filters(self, db_store, mock_session):
        """Test counting with filters."""
        filters = EventFilters(
            event_category=EventCategory.STATE,
            entity_type="Process"
        )
        
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        count = await db_store.count(filters)
        
        mock_session.execute.assert_called_once()
        assert count == 10
    
    @pytest.mark.asyncio
    async def test_delete_by_id(self, db_store, mock_session):
        """Test deleting event by ID."""
        event_id = uuid4()
        
        mock_result = MagicMock()
        mock_result.rowcount = 1
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.commit = AsyncMock()
        
        deleted = await db_store.delete_by_id(event_id)
        
        mock_session.execute.assert_called_once()
        mock_session.commit.assert_called_once()
        assert deleted is True
    
    @pytest.mark.asyncio
    async def test_delete_by_entity(self, db_store, mock_session):
        """Test deleting all events for an entity."""
        entity_type = "User"
        entity_id = uuid4()
        
        mock_result = MagicMock()
        mock_result.rowcount = 5
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.commit = AsyncMock()
        
        count = await db_store.delete_by_entity(entity_type, entity_id)
        
        mock_session.execute.assert_called_once()
        mock_session.commit.assert_called_once()
        assert count == 5
    
    @pytest.mark.asyncio
    async def test_cleanup(self, db_store, mock_session):
        """Test cleanup of expired events."""
        mock_result = MagicMock()
        mock_result.rowcount = 100
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.commit = AsyncMock()
        
        with patch('pattern_stack.atoms.config.settings.get_settings') as mock_settings:
            settings = MagicMock()
            settings.EVENT_RETENTION_DAYS = 30
            mock_settings.return_value = settings
            
            count = await db_store.cleanup()
            
            mock_session.execute.assert_called_once()
            mock_session.commit.assert_called_once()
            assert count == 100
    
    @pytest.mark.asyncio
    async def test_get_stats(self, db_store, mock_session):
        """Test getting event statistics."""
        # Mock the various count queries
        mock_results = [
            MagicMock(scalar=lambda: 1000),  # total
            MagicMock(scalar=lambda: 400),   # change
            MagicMock(scalar=lambda: 300),   # state
            MagicMock(scalar=lambda: 300),   # business
        ]
        
        mock_session.execute = AsyncMock(side_effect=mock_results)
        
        stats = await db_store.get_stats()
        
        assert stats.total_events == 1000
        assert stats.events_by_category[EventCategory.CHANGE] == 400
        assert stats.events_by_category[EventCategory.STATE] == 300
        assert stats.events_by_category[EventCategory.BUSINESS] == 300
    
    @pytest.mark.asyncio
    async def test_health_check(self, db_store, mock_session):
        """Test health check."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 500
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        health = await db_store.health_check()
        
        assert health["status"] == "healthy"
        assert health["backend"] == "database"
        assert health["event_count"] == 500
    
    @pytest.mark.asyncio
    async def test_eventbus_publish_failure(self, db_store_with_bus, mock_session):
        """Test that EventBus failures don't break event emission."""
        event_data = EventData(
            event_category=EventCategory.BUSINESS,
            event_type="test.event",
            entity_type="Test",
            entity_id=uuid4()
        )
        
        # Make EventBus publish fail
        db_store_with_bus._mock_bus.publish.side_effect = Exception("Bus error")
        
        mock_event = MagicMock(spec=SystemEvent)
        mock_event.to_dict.return_value = event_data.to_dict()
        
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        with patch('pattern_stack.atoms.events.backends.database.SystemEvent') as mock_model:
            mock_model.return_value = mock_event
            
            # Should not raise even if EventBus fails
            result = await db_store_with_bus.emit(event_data)
            
            # Event should still be stored
            assert result == mock_event
            mock_session.commit.assert_called_once()


class TestDatabaseEventStoreIntegration:
    """Integration tests with real database operations."""
    
    @pytest.mark.asyncio
    @pytest.mark.postgres
    async def test_real_database_operations(self):
        """Test with real database connection (requires postgres marker)."""
        from pattern_stack.atoms.data.session import get_db
        from pattern_stack.atoms.events.factory import get_event_store, reset_event_store
        
        # Ensure we get a fresh database backend
        reset_event_store()
        
        # This test will only run with --postgres flag
        store = get_event_store()
        
        if not isinstance(store, DatabaseEventStore):
            pytest.skip("Database backend not configured")
        
        # Create and emit an event
        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.integration",
            entity_type="TestEntity",
            entity_id=uuid4(),
            metadata={"test": "integration"}
        )
        
        event = await store.emit(event_data)
        assert event.id is not None
        
        # Query it back
        retrieved = await store.get_by_id(event.id)
        assert retrieved is not None
        assert retrieved.event_type == "test.integration"
        
        # Clean up
        await store.delete_by_id(event.id)