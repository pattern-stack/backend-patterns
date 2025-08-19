"""Tests for the EventService high-level API."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from pattern_stack.atoms.events import (
    EventCategory,
    EventService,
    MemoryEventStore,
)


class TestEventService:
    """Test the EventService high-level API."""

    @pytest.fixture
    def service(self) -> EventService:
        """Create an EventService with memory backend."""
        store = MemoryEventStore(max_events=100)
        return EventService(store=store)

    @pytest.mark.asyncio
    async def test_track_change(self, service: EventService):
        """Test tracking a field change."""
        entity_id = uuid4()
        user_id = uuid4()

        event = await service.track_change(
            entity_type="User",
            entity_id=entity_id,
            field_name="email",
            old_value="old@example.com",
            new_value="new@example.com",
            user_id=user_id,
            metadata={"reason": "user_request"},
        )

        assert event is not None
        assert event.event_category == EventCategory.CHANGE.value
        assert event.event_type == "user.email.changed"
        assert event.entity_type == "User"
        assert event.entity_id == entity_id
        assert event.field_name == "email"
        assert event.old_value == "old@example.com"
        assert event.new_value == "new@example.com"
        assert event.user_id == user_id
        assert event.metadata["reason"] == "user_request"

    @pytest.mark.asyncio
    async def test_track_changes_batch(self, service: EventService):
        """Test tracking multiple field changes."""
        entity_id = uuid4()

        changes = {
            "name": ("Old Name", "New Name"),
            "email": ("old@example.com", "new@example.com"),
            "phone": ("123", "456"),
        }

        events = await service.track_changes(
            entity_type="User", entity_id=entity_id, changes=changes
        )

        assert len(events) == 3

        # Verify each change was tracked
        field_names = {e.field_name for e in events}
        assert field_names == {"name", "email", "phone"}

    @pytest.mark.asyncio
    async def test_track_state_transition(self, service: EventService):
        """Test tracking state transitions."""
        entity_id = uuid4()
        user_id = uuid4()

        event = await service.track_state_transition(
            entity_type="Order",
            entity_id=entity_id,
            state_from="pending",
            state_to="confirmed",
            user_id=user_id,
            metadata={"payment_method": "credit_card"},
        )

        assert event.event_category == EventCategory.STATE.value
        assert event.event_type == "order.state.confirmed"
        assert event.state_from == "pending"
        assert event.state_to == "confirmed"

    @pytest.mark.asyncio
    async def test_track_business_event(self, service: EventService):
        """Test tracking business events."""
        entity_id = uuid4()
        user_id = uuid4()

        event = await service.track_business_event(
            event_type="order.placed",
            entity_type="Order",
            entity_id=entity_id,
            user_id=user_id,
            metadata={"total": 99.99, "items": 3},
        )

        assert event.event_category == EventCategory.BUSINESS.value
        assert event.event_type == "order.placed"
        assert event.metadata["total"] == 99.99
        assert event.metadata["items"] == 3

    @pytest.mark.asyncio
    async def test_get_entity_history(self, service: EventService):
        """Test getting complete entity history."""
        entity_id = uuid4()

        # Create various events
        await service.track_change(
            entity_type="User",
            entity_id=entity_id,
            field_name="name",
            old_value="Old",
            new_value="New",
        )

        await service.track_state_transition(
            entity_type="User",
            entity_id=entity_id,
            state_from="inactive",
            state_to="active",
        )

        await service.track_business_event(
            event_type="user.verified", entity_type="User", entity_id=entity_id
        )

        # Get full history
        history = await service.get_entity_history(
            entity_type="User", entity_id=entity_id
        )

        assert len(history) == 3

        # Verify all event types are included
        categories = {e.event_category for e in history}
        assert categories == {
            EventCategory.CHANGE.value,
            EventCategory.STATE.value,
            EventCategory.BUSINESS.value,
        }

    @pytest.mark.asyncio
    async def test_get_entity_changes(self, service: EventService):
        """Test getting change history for an entity."""
        entity_id = uuid4()

        # Track multiple changes
        await service.track_change(
            entity_type="User",
            entity_id=entity_id,
            field_name="email",
            old_value="v1",
            new_value="v2",
        )

        await service.track_change(
            entity_type="User",
            entity_id=entity_id,
            field_name="email",
            old_value="v2",
            new_value="v3",
        )

        await service.track_change(
            entity_type="User",
            entity_id=entity_id,
            field_name="name",
            old_value="n1",
            new_value="n2",
        )

        # Get all changes
        all_changes = await service.get_entity_changes(
            entity_type="User", entity_id=entity_id
        )
        assert len(all_changes) == 3

        # Get email changes only
        email_changes = await service.get_entity_changes(
            entity_type="User", entity_id=entity_id, field_name="email"
        )
        assert len(email_changes) == 2
        assert all(e.field_name == "email" for e in email_changes)

    @pytest.mark.asyncio
    async def test_get_entity_state_history(self, service: EventService):
        """Test getting state transition history."""
        entity_id = uuid4()

        # Track state transitions
        states = [
            (None, "pending"),
            ("pending", "processing"),
            ("processing", "completed"),
        ]

        for state_from, state_to in states:
            await service.track_state_transition(
                entity_type="Order",
                entity_id=entity_id,
                state_from=state_from,
                state_to=state_to,
            )

        history = await service.get_entity_state_history(
            entity_type="Order", entity_id=entity_id
        )

        assert len(history) == 3
        assert all(e.event_category == EventCategory.STATE.value for e in history)

        # Verify transitions in reverse order (most recent first)
        assert history[0].state_to == "completed"
        assert history[2].state_to == "pending"

    @pytest.mark.asyncio
    async def test_get_user_activity(self, service: EventService):
        """Test getting user activity."""
        user_id = uuid4()
        other_user_id = uuid4()

        # Create events by user
        await service.track_change(
            entity_type="Document",
            entity_id=uuid4(),
            field_name="title",
            old_value="Old",
            new_value="New",
            user_id=user_id,
        )

        await service.track_business_event(
            event_type="document.shared",
            entity_type="Document",
            entity_id=uuid4(),
            user_id=user_id,
        )

        # Create event by different user
        await service.track_change(
            entity_type="Document",
            entity_id=uuid4(),
            field_name="content",
            old_value="x",
            new_value="y",
            user_id=other_user_id,
        )

        # Get user activity
        activity = await service.get_user_activity(user_id)

        assert len(activity) == 2
        assert all(e.user_id == user_id for e in activity)

    @pytest.mark.asyncio
    async def test_get_recent_events(self, service: EventService):
        """Test getting recent events."""
        # Create some events
        for i in range(5):
            await service.track_business_event(
                event_type=f"test.event.{i}", entity_type="Test", entity_id=uuid4()
            )

        # Get recent events
        recent = await service.get_recent_events(entity_type="Test", hours=1)

        assert len(recent) == 5
        assert all(e.entity_type == "Test" for e in recent)

    @pytest.mark.asyncio
    async def test_get_statistics(self, service: EventService):
        """Test getting event statistics."""
        # Create various events
        for _ in range(3):
            await service.track_change(
                entity_type="User",
                entity_id=uuid4(),
                field_name="name",
                old_value="old",
                new_value="new",
            )

        for _ in range(2):
            await service.track_state_transition(
                entity_type="Order",
                entity_id=uuid4(),
                state_from="new",
                state_to="pending",
            )

        stats = await service.get_statistics()

        assert stats.total_count >= 5
        assert EventCategory.CHANGE.value in stats.counts_by_category
        assert EventCategory.STATE.value in stats.counts_by_category

    @pytest.mark.asyncio
    async def test_count_events(self, service: EventService):
        """Test counting events."""
        # Create events
        entity_id = uuid4()

        for _ in range(3):
            await service.track_change(
                entity_type="User",
                entity_id=entity_id,
                field_name="field",
                old_value="old",
                new_value="new",
            )

        # Count change events
        count = await service.count_events(
            event_category=EventCategory.CHANGE, entity_type="User"
        )

        assert count >= 3

    @pytest.mark.asyncio
    async def test_cleanup_expired(self, service: EventService):
        """Test cleaning up expired events."""
        # Create expired event
        await service.track_business_event(
            event_type="test.expired",
            entity_type="Test",
            entity_id=uuid4(),
            expires_in_days=-1,  # Expired yesterday
        )

        # Create non-expired event
        await service.track_business_event(
            event_type="test.valid",
            entity_type="Test",
            entity_id=uuid4(),
            expires_in_days=1,  # Expires tomorrow
        )

        # Cleanup
        cleaned = await service.cleanup_expired()

        assert cleaned >= 1

    @pytest.mark.asyncio
    async def test_delete_entity_events(self, service: EventService):
        """Test deleting all events for an entity (GDPR)."""
        entity_id = uuid4()

        # Create events for entity
        for i in range(3):
            await service.track_change(
                entity_type="User",
                entity_id=entity_id,
                field_name=f"field{i}",
                old_value=f"old{i}",
                new_value=f"new{i}",
            )

        # Delete entity events
        deleted = await service.delete_entity_events(
            entity_type="User", entity_id=entity_id
        )

        assert deleted == 3

        # Verify they're gone
        history = await service.get_entity_history(
            entity_type="User", entity_id=entity_id
        )
        assert len(history) == 0

    @pytest.mark.asyncio
    async def test_expiration_days(self, service: EventService):
        """Test event expiration setting."""
        entity_id = uuid4()

        # Track with expiration
        event = await service.track_change(
            entity_type="User",
            entity_id=entity_id,
            field_name="temp_field",
            old_value="old",
            new_value="new",
            expires_in_days=30,
        )

        assert event.expires_at is not None

        # Check expiration is roughly 30 days from now
        now = datetime.now(UTC)
        diff = event.expires_at - now
        assert 29 <= diff.days <= 30

    @pytest.mark.asyncio
    async def test_health_check(self, service: EventService):
        """Test service health check."""
        health = await service.health_check()

        assert health["status"] == "healthy"
        assert "backend" in health
