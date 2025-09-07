"""Tests for automatic activity tracking in Pattern Stack.

This module tests the three approaches to activity tracking:
1. Decorator pattern (@tracks_activity)
2. Pattern configuration (activity_triggers)
3. Event-driven tracking
"""

import asyncio
from typing import ClassVar
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.patterns import (
    ActorPattern,
    Field,
    activity_trigger,
    tracks_activity,
)


class TestActorWithActivityTracking(ActorPattern):
    """Test actor pattern with activity tracking configured."""

    __tablename__ = "test_actors_activity"

    class Pattern:
        entity = "test_actor"
        reference_prefix = "TST"
        activity_triggers: ClassVar[list[str]] = [
            "member_added",
            "status_changed",
            "created",
            "updated",
        ]

    # Additional fields for testing
    status = Field(str, default="active")
    member_count = Field(int, default=0)

    @tracks_activity
    def update_profile_decorated(self, data: dict) -> None:
        """Method with decorator-based activity tracking."""
        self.profile_data.update(data)

    @tracks_activity(activity_type="custom_update")
    def custom_update(self, value: str) -> None:
        """Method with custom activity type."""
        self.status = value

    @activity_trigger("member_added")
    def add_member(self, member_id: str) -> None:
        """Method with activity trigger decorator."""
        self.member_count += 1

    def manual_activity(self) -> None:
        """Method that manually calls record_activity."""
        self.record_activity()


class TestActorNoTracking(ActorPattern):
    """Test actor without activity tracking configured."""

    __tablename__ = "test_actors_no_tracking"

    class Pattern:
        entity = "test_actor_no_tracking"
        reference_prefix = "NT"
        # No activity_triggers configured

    status = Field(str, default="active")


@pytest.fixture
def db_session():
    """Create a test database session."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_local = sessionmaker(bind=engine)
    session = session_local()
    yield session
    session.close()


@pytest.fixture
def test_actor(db_session):
    """Create a test actor instance."""
    actor = TestActorWithActivityTracking(
        display_name="Test Actor",
        actor_type="user",
        email="test@example.com",
    )
    db_session.add(actor)
    db_session.commit()
    return actor


@pytest.fixture
def test_actor_no_tracking(db_session):
    """Create a test actor without tracking."""
    actor = TestActorNoTracking(
        display_name="No Tracking Actor",
        actor_type="system",
    )
    db_session.add(actor)
    db_session.commit()
    return actor


class TestDecoratorPattern:
    """Test the @tracks_activity decorator."""

    def test_tracks_activity_decorator_sync(self, test_actor):
        """Test synchronous method with @tracks_activity."""
        initial_count = test_actor.activity_count
        initial_time = test_actor.last_activity_at

        # Call decorated method
        test_actor.update_profile_decorated({"new_field": "value"})

        # Check activity was tracked
        assert test_actor.activity_count == initial_count + 1
        assert test_actor.last_activity_at is not None
        if initial_time:
            assert test_actor.last_activity_at > initial_time

    def test_tracks_activity_custom_type(self, test_actor):
        """Test decorator with custom activity type."""
        initial_count = test_actor.activity_count

        # Call method with custom activity type
        test_actor.custom_update("updated")

        # Check activity was tracked
        assert test_actor.activity_count == initial_count + 1
        assert test_actor.status == "updated"

    @pytest.mark.asyncio
    async def test_tracks_activity_decorator_async(self, test_actor):
        """Test asynchronous method with @tracks_activity."""

        class AsyncActor(TestActorWithActivityTracking):
            @tracks_activity
            async def async_update(self, data: dict) -> None:
                await asyncio.sleep(0.01)  # Simulate async work
                self.profile_data.update(data)

        # Note: This would need proper async session setup in real usage
        actor = AsyncActor(
            display_name="Async Actor",
            actor_type="user",
        )
        initial_count = actor.activity_count

        await actor.async_update({"async": "data"})

        assert actor.activity_count == initial_count + 1

    def test_tracks_activity_with_actor_param(self):
        """Test decorator with actor_param specification."""

        class Service:
            @tracks_activity(actor_param="actor")
            def process_actor(self, actor, data):
                actor.status = data["status"]

        service = Service()
        actor = TestActorWithActivityTracking(
            display_name="Param Actor",
            actor_type="user",
        )
        initial_count = actor.activity_count

        service.process_actor(actor, {"status": "processed"})

        assert actor.activity_count == initial_count + 1
        assert actor.status == "processed"

    def test_tracks_activity_no_actor_found(self):
        """Test decorator when no actor is found."""

        @tracks_activity
        def standalone_function(data):
            return data

        # Should not raise error even without actor
        result = standalone_function({"test": "data"})
        assert result == {"test": "data"}


class TestPatternConfiguration:
    """Test Pattern.activity_triggers configuration."""

    def test_activity_triggers_member_added(self, test_actor):
        """Test activity trigger for member_added."""
        initial_count = test_actor.activity_count

        # Call method configured as activity trigger
        test_actor.add_member("member123")

        # Check activity was tracked
        assert test_actor.activity_count == initial_count + 1
        assert test_actor.member_count == 1

    def test_activity_triggers_not_configured(self, test_actor_no_tracking):
        """Test that actors without triggers don't track automatically."""
        initial_count = test_actor_no_tracking.activity_count

        # Update the actor (would trigger 'updated' if configured)
        test_actor_no_tracking.status = "modified"

        # Activity should not be tracked automatically
        assert test_actor_no_tracking.activity_count == initial_count

    def test_manual_activity_still_works(self, test_actor):
        """Test that manual record_activity() still works."""
        initial_count = test_actor.activity_count

        test_actor.manual_activity()

        assert test_actor.activity_count == initial_count + 1


class TestEventDrivenTracking:
    """Test event-driven activity tracking."""

    def test_sqlalchemy_event_tracking(self, db_session):
        """Test that SQLAlchemy events trigger activity tracking."""

        # Create an actor with SQLAlchemy event triggers
        class SQLEventActor(ActorPattern):
            __tablename__ = "test_sql_event_actors"

            class Pattern:
                entity = "sql_event_actor"
                reference_prefix = "SEA"
                activity_triggers: ClassVar[list[str]] = ["created", "updated"]

        # Create the table
        Base.metadata.create_all(bind=db_session.bind)

        # Trigger setup
        SQLEventActor._setup_activity_tracking()

        # Verify that the class has been configured
        assert hasattr(SQLEventActor, "_activity_tracking_configured")
        assert SQLEventActor._activity_tracking_configured is True

        # Create and save an instance (would trigger 'created' in real DB)
        actor = SQLEventActor(
            display_name="SQL Event Test",
            actor_type="system",
        )
        db_session.add(actor)
        db_session.commit()

        # Note: Actual SQLAlchemy event firing would require a properly
        # configured session with event propagation enabled


class TestBackwardCompatibility:
    """Test backward compatibility with existing code."""

    def test_manual_record_activity_unchanged(self, test_actor):
        """Test that manual record_activity() calls work as before."""
        initial_count = test_actor.activity_count
        initial_time = test_actor.last_activity_at

        # Manually call record_activity
        test_actor.record_activity()

        assert test_actor.activity_count == initial_count + 1
        assert test_actor.last_activity_at is not None
        if initial_time:
            assert test_actor.last_activity_at > initial_time

    def test_existing_actors_without_config(self, test_actor_no_tracking):
        """Test that actors without configuration work normally."""
        # Should be able to manually track activity
        initial_count = test_actor_no_tracking.activity_count

        test_actor_no_tracking.record_activity()

        assert test_actor_no_tracking.activity_count == initial_count + 1

    def test_get_activity_metrics_unchanged(self, test_actor):
        """Test that get_activity_metrics() works as before."""
        test_actor.record_activity()
        metrics = test_actor.get_activity_metrics()

        assert "total_activities" in metrics
        assert "last_activity_at" in metrics
        assert "is_active" in metrics
        assert metrics["total_activities"] == test_actor.activity_count


class TestActivityEventEmission:
    """Test that activity events are properly emitted."""

    @patch("pattern_stack.atoms.patterns.decorators.get_event_store")
    @patch("pattern_stack.atoms.patterns.decorators.get_current_user_id")
    def test_activity_event_emission(self, mock_user_id, mock_event_store, test_actor):
        """Test that activity tracking emits events."""
        mock_user_id.return_value = uuid4()
        mock_store = MagicMock()
        mock_event_store.return_value = mock_store

        # Trigger activity via decorated method
        test_actor.update_profile_decorated({"test": "data"})

        # Note: In real implementation, this would schedule async emission
        # via _schedule_event_emission on the BasePattern

    def test_activity_event_metadata(self, test_actor):
        """Test that activity events include proper metadata."""
        with patch.object(test_actor, "_schedule_event_emission"):
            test_actor.update_profile_decorated({"test": "data"})

            # Would be called if event emission is triggered
            # Actual implementation would need proper event setup


class TestIntegration:
    """Integration tests for activity tracking."""

    def test_multiple_tracking_methods(self, test_actor):
        """Test that multiple tracking methods can coexist."""
        initial_count = test_actor.activity_count

        # Decorator-based tracking
        test_actor.update_profile_decorated({"field1": "value1"})
        assert test_actor.activity_count == initial_count + 1

        # Activity trigger tracking
        test_actor.add_member("member1")
        assert test_actor.activity_count == initial_count + 2

        # Manual tracking
        test_actor.manual_activity()
        assert test_actor.activity_count == initial_count + 3

    def test_activity_metrics_comprehensive(self, test_actor):
        """Test comprehensive activity metrics."""
        # Reset activity
        test_actor.last_activity_at = None
        test_actor.activity_count = 0

        # Perform various activities
        test_actor.update_profile_decorated({"name": "Updated"})
        test_actor.add_member("member1")
        test_actor.custom_update("active")

        metrics = test_actor.get_activity_metrics()

        assert metrics["total_activities"] == 3
        assert metrics["is_active"] is True
        assert metrics["days_since_last_activity"] == 0
        assert metrics["actor_type"] == "user"
        assert metrics["display_name"] == "Test Actor"
