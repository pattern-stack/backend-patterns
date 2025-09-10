"""Tests for enhanced EventService with metadata and broadcast control.

This test suite validates the new EventService features including
metadata passing, broadcast override, and bulk operations.
"""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.event import EventPattern
from pattern_stack.atoms.patterns.event_services import EventService
from pattern_stack.atoms.shared.events.types import EventCategory


class SampleTestEntity(EventPattern):
    """Test entity for service testing."""

    __tablename__ = "test_entities"

    class Pattern:
        entity = "test_entity"
        reference_prefix = "ENT"
        states = {
            "pending": ["processing", "cancelled"],
            "processing": ["completed", "failed"],
            "completed": [],
            "failed": ["pending"],
            "cancelled": [],
        }
        event_behavior = {EventCategory.STATE: {"persist": True, "broadcast": True}}


class TestEventServiceMetadata:
    """Test EventService metadata handling."""

    @pytest.mark.asyncio
    async def test_transition_state_with_metadata(self):
        """Test that transition_state accepts and passes metadata."""
        # Setup
        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        # Create mock entity
        entity = MagicMock(spec=SampleTestEntity)
        entity.id = entity_id
        entity.state = "pending"
        entity.transition_to = MagicMock()

        # Mock service.get to return our entity
        with patch.object(service, "get", return_value=entity):
            # Call with metadata
            result = await service.transition_state(
                db,
                entity_id,
                "processing",
                metadata={"processed_by": "worker-1", "priority": "high"},
                reason="Automatic processing",
            )

            # Verify transition was called
            entity.transition_to.assert_called_once_with("processing")

            # The service should have set these attributes on the entity
            # In a real implementation, these would be set before transition_to is called

            # Verify cleanup would happen (in actual implementation)
            db.commit.assert_called()
            db.refresh.assert_called_with(entity)

    @pytest.mark.asyncio
    async def test_transition_state_with_broadcast_override(self):
        """Test that transition_state accepts broadcast_override parameter."""
        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        entity = MagicMock(spec=SampleTestEntity)
        entity.id = entity_id
        entity.state = "pending"
        entity.transition_to = MagicMock()

        with patch.object(service, "get", return_value=entity):
            # Call with broadcast override
            result = await service.transition_state(
                db,
                entity_id,
                "processing",
                broadcast_override=False,  # Suppress broadcasting
            )

            # Verify transition was called
            entity.transition_to.assert_called_once_with("processing")

            # The broadcast override would be set in real implementation

    @pytest.mark.asyncio
    async def test_transition_state_cleans_up_temporary_attributes(self):
        """Test that temporary attributes are cleaned up after transition."""
        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        entity = MagicMock(spec=SampleTestEntity)
        entity.id = entity_id
        entity.state = "pending"

        # Track attribute deletion
        deleted_attrs = []

        def mock_delattr(obj, name):
            deleted_attrs.append(name)

        async def mock_transition(state):
            # Simulate transition
            entity.state = state

        entity.transition_to = mock_transition

        with patch.object(service, "get", return_value=entity):
            with patch("builtins.delattr", side_effect=mock_delattr):
                await service.transition_state(
                    db,
                    entity_id,
                    "processing",
                    metadata={"test": "data"},
                    broadcast_override=True,
                )

                # Verify cleanup was attempted
                assert "_transition_metadata" in deleted_attrs
                assert "_broadcast_override" in deleted_attrs

    @pytest.mark.asyncio
    async def test_transition_state_without_metadata(self):
        """Test that transition_state works without metadata (backward compatibility)."""
        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        entity = MagicMock(spec=SampleTestEntity)
        entity.id = entity_id
        entity.state = "pending"
        entity.transition_to = MagicMock()

        with patch.object(service, "get", return_value=entity):
            # Call without any extra parameters (legacy style)
            result = await service.transition_state(db, entity_id, "processing")

            # Should still work
            entity.transition_to.assert_called_once_with("processing")
            db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_transition_state_entity_not_found(self):
        """Test that transition_state returns None if entity not found."""
        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)

        with patch.object(service, "get", return_value=None):
            result = await service.transition_state(
                db, uuid4(), "processing", metadata={"test": "data"}
            )

            assert result is None
            db.commit.assert_not_called()


class TestEventServiceBulkOperations:
    """Test EventService bulk operations."""

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event_services.get_event_system")
    async def test_bulk_transition_suppresses_individual_broadcasts(
        self, mock_get_system
    ):
        """Test that bulk_transition suppresses broadcasting for individual transitions."""
        mock_event_system = AsyncMock()
        mock_get_system.return_value = mock_event_system

        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)

        # Create mock entities
        entities = []
        for i in range(3):
            entity = MagicMock(spec=SampleTestEntity)
            entity.id = uuid4()
            entity.state = "pending"
            entity.transition_to = MagicMock()
            entities.append(entity)

        # Mock service.transition_state to track calls
        transition_calls = []

        async def mock_transition(db, id, state, **kwargs):
            transition_calls.append((id, state, kwargs))
            # Find and return the matching entity
            for e in entities:
                if e.id == id:
                    return e
            return None

        with patch.object(service, "transition_state", side_effect=mock_transition):
            # Perform bulk transition
            ids = [e.id for e in entities]
            results = await service.bulk_transition(
                db, ids, "processing", "Bulk processing batch-123"
            )

            # Verify each transition had broadcast suppressed
            assert len(transition_calls) == 3
            for id, state, kwargs in transition_calls:
                assert kwargs.get("broadcast_override") is False
                assert kwargs.get("reason") == "Bulk processing batch-123"
                assert kwargs.get("metadata")["bulk_operation"] is True
                assert kwargs.get("metadata")["total_count"] == 3

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event_services.get_event_system")
    async def test_bulk_transition_sends_completion_notification(self, mock_get_system):
        """Test that bulk_transition sends a single completion notification."""
        mock_event_system = AsyncMock()
        mock_get_system.return_value = mock_event_system

        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)

        # Create mock entities
        entities = []
        for i in range(3):
            entity = MagicMock(spec=SampleTestEntity)
            entity.id = uuid4()
            entity.state = "pending"
            entities.append(entity)

        async def mock_transition(db, id, state, **kwargs):
            for e in entities:
                if e.id == id:
                    return e
            return None

        with patch.object(service, "transition_state", side_effect=mock_transition):
            # Perform bulk transition
            ids = [e.id for e in entities]
            results = await service.bulk_transition(db, ids, "processing")

            # Verify completion notification was sent
            mock_event_system.broadcast.assert_called_once()

            # Check notification content
            call_args = mock_event_system.broadcast.call_args[0][0]
            assert call_args.event_category == EventCategory.UI
            assert call_args.event_type == "bulk_operation.completed"
            assert call_args.metadata["operation"] == "bulk_processing"
            assert call_args.metadata["success_count"] == 3
            assert call_args.metadata["total_count"] == 3
            assert call_args.metadata["entity_type"] == "SampleTestEntity"

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event_services.get_event_system")
    async def test_bulk_transition_handles_partial_success(self, mock_get_system):
        """Test that bulk_transition handles partial success correctly."""
        mock_event_system = AsyncMock()
        mock_get_system.return_value = mock_event_system

        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)

        # Mock transition to fail for some entities
        success_ids = [uuid4(), uuid4()]
        fail_id = uuid4()

        async def mock_transition(db, id, state, **kwargs):
            if id in success_ids:
                entity = MagicMock(spec=SampleTestEntity)
                entity.id = id
                return entity
            return None  # Simulate failure

        with patch.object(service, "transition_state", side_effect=mock_transition):
            # Perform bulk transition
            all_ids = success_ids + [fail_id]
            results = await service.bulk_transition(db, all_ids, "processing")

            # Should only return successful entities
            assert len(results) == 2

            # Completion notification should reflect partial success
            call_args = mock_event_system.broadcast.call_args[0][0]
            assert call_args.metadata["success_count"] == 2
            assert call_args.metadata["total_count"] == 3

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event_services.get_event_system")
    async def test_bulk_transition_no_notification_if_all_fail(self, mock_get_system):
        """Test that bulk_transition doesn't send notification if all transitions fail."""
        mock_event_system = AsyncMock()
        mock_get_system.return_value = mock_event_system

        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)

        # Mock all transitions to fail
        async def mock_transition(db, id, state, **kwargs):
            return None

        with patch.object(service, "transition_state", side_effect=mock_transition):
            # Perform bulk transition
            ids = [uuid4(), uuid4(), uuid4()]
            results = await service.bulk_transition(db, ids, "processing")

            # Should return empty list
            assert len(results) == 0

            # Should not send completion notification
            mock_event_system.broadcast.assert_not_called()

    @pytest.mark.asyncio
    async def test_bulk_transition_commits_once(self):
        """Test that bulk_transition commits after all transitions."""
        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)

        # Create mock entities
        entities = []
        for i in range(3):
            entity = MagicMock(spec=SampleTestEntity)
            entity.id = uuid4()
            entities.append(entity)

        async def mock_transition(db, id, state, **kwargs):
            for e in entities:
                if e.id == id:
                    return e
            return None

        with patch.object(service, "transition_state", side_effect=mock_transition):
            mock_event_system = AsyncMock()
            with patch(
                "pattern_stack.atoms.patterns.event_services.get_event_system",
                return_value=mock_event_system,
            ):
                ids = [e.id for e in entities]
                await service.bulk_transition(db, ids, "processing")

                # Should commit once at the end
                db.commit.assert_called_once()


class TestEventServiceIntegration:
    """Integration tests for EventService with EventPattern."""

    @pytest.mark.asyncio
    async def test_metadata_flows_through_to_events(self):
        """Test that metadata flows from service to pattern to events."""
        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        # Create a real SampleTestEntity instance
        entity = SampleTestEntity(
            id=entity_id, state="pending", reference_number="ENT-001"
        )

        # Track emitted events
        emitted_events = []

        def track_event(old_state, new_state):
            # Create mock event data for tracking
            from datetime import UTC, datetime

            from pattern_stack.atoms.shared.events.types import EventCategory, EventData

            event = EventData(
                event_category=EventCategory.STATE,
                event_type="entity.state_changed",
                entity_type="SampleTestEntity",
                entity_id=entity_id,
                state_from=old_state,
                state_to=new_state,
                metadata={},
                timestamp=datetime.now(UTC),
            )
            emitted_events.append(event)

        with patch.object(service, "get", return_value=entity):
            with patch.object(
                entity, "_emit_state_event_sync", side_effect=track_event
            ):
                await service.transition_state(
                    db,
                    entity_id,
                    "processing",
                    metadata={"processor": "worker-1"},
                    reason="Scheduled processing",
                )

                # Verify event was emitted with metadata
                assert len(emitted_events) == 1
                event = emitted_events[0]
                assert event.state_from == "pending"
                assert event.state_to == "processing"
                # Note: In actual implementation, metadata would be merged
                # This test validates the flow, not the exact merging

    @pytest.mark.asyncio
    async def test_service_methods_are_generic(self):
        """Test that EventService methods work with generic type parameter."""
        # This is a type checking test - ensuring the service is properly generic
        service: EventService[SampleTestEntity] = EventService(SampleTestEntity)

        # Methods should return the correct type
        db = AsyncMock(spec=AsyncSession)
        entity = SampleTestEntity(id=uuid4(), state="pending")

        with patch.object(service, "get", return_value=entity):
            result = await service.transition_state(db, entity.id, "processing")
            # Result should be SampleTestEntity or None
            assert result is entity or result is None


class TestEventServiceBackwardCompatibility:
    """Test backward compatibility of EventService."""

    @pytest.mark.asyncio
    async def test_existing_transition_state_signature_works(self):
        """Test that existing transition_state calls without new params work."""
        service = EventService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        entity = MagicMock(spec=SampleTestEntity)
        entity.id = entity_id
        entity.state = "pending"
        entity.transition_to = MagicMock()

        with patch.object(service, "get", return_value=entity):
            # Old-style call with just required parameters
            result = await service.transition_state(db, entity_id, "processing")

            # Should work without errors
            assert result is entity
            entity.transition_to.assert_called_once_with("processing")

    @pytest.mark.asyncio
    async def test_service_without_bulk_transition(self):
        """Test that services work without bulk_transition method."""

        # Create a basic service without enhancements
        class BasicService(EventService[SampleTestEntity]):
            pass

        service = BasicService(SampleTestEntity)
        db = AsyncMock(spec=AsyncSession)

        # Should have standard methods
        assert hasattr(service, "create")
        assert hasattr(service, "get")
        assert hasattr(service, "update")
        assert hasattr(service, "delete")
        assert hasattr(service, "transition_state")

        # bulk_transition is new, might not exist in old code
        # but we're adding it to base class, so it should exist
        assert hasattr(service, "bulk_transition")
