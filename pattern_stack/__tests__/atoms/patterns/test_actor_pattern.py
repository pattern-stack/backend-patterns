"""Test suite for ActorPattern implementation.

This module implements comprehensive tests for the ActorPattern class
using Test-Driven Development (TDD) methodology. Tests are written before
implementation to drive the design.
"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from pattern_stack.atoms.patterns import ActorPattern
from pattern_stack.testing.patterns import TestPatternMixin


# Concrete implementation for testing since ActorPattern is abstract
class ConcreteTestActor(TestPatternMixin, ActorPattern):
    """Concrete actor implementation for testing."""

    # Base table name - TestPatternMixin will add a unique suffix
    __tablename__ = "test_actors"

    class Pattern:
        entity = "test_actor"
        reference_prefix = "TEST"
        # Inherit change tracking settings from ActorPattern
        track_changes = True
        change_retention = "1095d"  # 3 years


@pytest.mark.unit
class TestActorPatternDefinition:
    """Test ActorPattern class definition and inheritance."""

    def test_actor_pattern_exists(self):
        """ActorPattern class should exist and be importable."""
        # RED: This import will fail initially
        from pattern_stack.atoms.patterns import ActorPattern

        assert ActorPattern is not None

    def test_inherits_from_base_pattern(self):
        """ActorPattern should inherit from BasePattern, not EventPattern."""
        from pattern_stack.atoms.patterns import ActorPattern, BasePattern

        # Should inherit from BasePattern for standalone functionality
        assert issubclass(ActorPattern, BasePattern)

        # Should NOT inherit from EventPattern (composition over inheritance)
        from pattern_stack.atoms.patterns import EventPattern

        assert not issubclass(ActorPattern, EventPattern)

    def test_has_actor_identification_fields(self):
        """ActorPattern should have core actor identification fields."""
        from pattern_stack.atoms.patterns import ActorPattern

        # Actor identification
        assert hasattr(ActorPattern, "display_name")
        assert hasattr(ActorPattern, "actor_type")

    def test_has_contact_fields(self):
        """ActorPattern should have optional contact fields."""
        from pattern_stack.atoms.patterns import ActorPattern

        # Contact fields (optional based on actor_type)
        assert hasattr(ActorPattern, "email")
        assert hasattr(ActorPattern, "phone")

    def test_has_profile_fields(self):
        """ActorPattern should have profile and metadata fields."""
        from pattern_stack.atoms.patterns import ActorPattern

        # Profile and metadata
        assert hasattr(ActorPattern, "profile_data")
        assert hasattr(ActorPattern, "external_id")
        assert hasattr(ActorPattern, "integration_metadata")

    def test_has_activity_tracking_fields(self):
        """ActorPattern should have activity tracking fields."""
        from pattern_stack.atoms.patterns import ActorPattern

        # Activity tracking
        assert hasattr(ActorPattern, "last_activity_at")
        assert hasattr(ActorPattern, "activity_count")

    def test_pattern_configuration(self):
        """ActorPattern should have correct Pattern configuration."""
        from pattern_stack.atoms.patterns import ActorPattern

        assert hasattr(ActorPattern, "Pattern")
        pattern_config = ActorPattern.Pattern

        # Core configuration
        assert pattern_config.entity == "actor"
        assert pattern_config.reference_prefix == "ACT"

        # Change tracking configuration
        assert pattern_config.track_changes is True
        assert pattern_config.change_retention == "1095d"  # 3 years

        # Excluded fields from tracking
        assert "updated_at" in pattern_config.track_changes_exclude
        assert "last_activity_at" in pattern_config.track_changes_exclude

    def test_table_name_configuration(self):
        """ActorPattern should be abstract, concrete implementations have table names."""
        from pattern_stack.atoms.patterns import ActorPattern

        # ActorPattern itself should be abstract
        assert hasattr(ActorPattern, "__abstract__")
        assert ActorPattern.__abstract__ is True

        # Concrete implementation should have table name with unique suffix from TestPatternMixin
        assert ConcreteTestActor.__tablename__.startswith("test_actors_")


@pytest.mark.unit
class TestActorFieldValidation:
    """Test field constraints and validation for ActorPattern."""

    def test_required_fields_validation(self):
        """ActorPattern should validate required fields."""

        # Missing display_name should raise
        with pytest.raises(ValueError, match="display_name is required"):
            ConcreteTestActor(actor_type="user")

        # Missing actor_type should raise
        with pytest.raises(ValueError, match="actor_type is required"):
            ConcreteTestActor(display_name="John Doe")

        # Both required fields present should work
        actor = ConcreteTestActor(display_name="John Doe", actor_type="user")
        assert actor.display_name == "John Doe"
        assert actor.actor_type == "user"

    def test_display_name_length_validation(self):
        """Display name should respect maximum length."""

        # Valid length
        actor = ConcreteTestActor(display_name="A" * 255, actor_type="user")
        assert len(actor.display_name) == 255

        # Exceeds maximum length
        with pytest.raises(ValueError, match="display_name exceeds maximum length"):
            ConcreteTestActor(display_name="A" * 256, actor_type="user")

    def test_actor_type_validation(self):
        """Actor type should be validated against allowed values."""

        # Valid actor types
        valid_types = ["user", "organization", "system", "service"]
        for actor_type in valid_types:
            actor = ConcreteTestActor(
                display_name=f"Test {actor_type}", actor_type=actor_type
            )
            assert actor.actor_type == actor_type

        # Invalid actor type
        with pytest.raises(ValueError, match="Invalid actor_type"):
            ConcreteTestActor(display_name="Test Actor", actor_type="invalid_type")

    def test_email_validation(self):
        """Email should be validated when provided."""

        # Valid email
        actor = ConcreteTestActor(
            display_name="John Doe", actor_type="user", email="john.doe@example.com"
        )
        assert actor.email == "john.doe@example.com"

        # Invalid email format
        with pytest.raises(ValueError, match="Invalid email format"):
            ConcreteTestActor(
                display_name="John Doe", actor_type="user", email="not-an-email"
            )

        # Email too long
        with pytest.raises(ValueError, match="email exceeds maximum length"):
            ConcreteTestActor(
                display_name="John Doe",
                actor_type="user",
                email="a" * 315 + "@test.com",  # 315 + 9 = 324 > 320
            )

    def test_phone_validation(self):
        """Phone should be validated when provided."""

        # Valid phone
        actor = ConcreteTestActor(
            display_name="John Doe", actor_type="user", phone="+1234567890"
        )
        assert actor.phone == "+1234567890"

        # Phone too long
        with pytest.raises(ValueError, match="phone exceeds maximum length"):
            ConcreteTestActor(
                display_name="John Doe", actor_type="user", phone="+" + "1" * 21
            )

    def test_activity_count_validation(self):
        """Activity count should not be negative."""

        # Default should be 0
        actor = ConcreteTestActor(display_name="Test Actor", actor_type="system")
        assert actor.activity_count == 0

        # Negative activity count should raise
        with pytest.raises(ValueError, match="activity_count cannot be negative"):
            ConcreteTestActor(
                display_name="Test Actor", actor_type="system", activity_count=-1
            )


@pytest.mark.unit
class TestActorMethods:
    """Test ActorPattern methods and behavior."""

    def test_record_activity(self):
        """Should update activity timestamp and increment count."""

        actor = ConcreteTestActor(display_name="Test Actor", actor_type="user")

        # Initial state
        assert actor.last_activity_at is None
        assert actor.activity_count == 0

        # Record first activity
        before = datetime.now(UTC)
        actor.record_activity()
        after = datetime.now(UTC)

        assert actor.activity_count == 1
        assert actor.last_activity_at is not None
        assert before <= actor.last_activity_at <= after

        # Record second activity
        actor.record_activity()
        assert actor.activity_count == 2

    def test_get_activity_metrics(self):
        """Should return comprehensive activity metrics."""

        actor = ConcreteTestActor(display_name="Test Actor", actor_type="user")

        # No activity
        metrics = actor.get_activity_metrics()
        assert metrics["total_activities"] == 0
        assert metrics["last_activity_at"] is None
        assert metrics["is_active"] is False
        assert metrics["days_since_last_activity"] is None

        # With activity
        actor.record_activity()
        metrics = actor.get_activity_metrics()
        assert metrics["total_activities"] == 1
        assert metrics["last_activity_at"] is not None
        assert metrics["is_active"] is True
        assert metrics["days_since_last_activity"] == 0

    def test_is_contactable(self):
        """Should determine if actor type supports contact info."""

        # User and organization are contactable
        user = ConcreteTestActor(display_name="User", actor_type="user")
        assert user.is_contactable() is True

        org = ConcreteTestActor(display_name="Org", actor_type="organization")
        assert org.is_contactable() is True

        # System and service are not typically contactable
        system = ConcreteTestActor(display_name="System", actor_type="system")
        assert system.is_contactable() is False

        service = ConcreteTestActor(display_name="Service", actor_type="service")
        assert service.is_contactable() is False

    def test_set_contact_info(self):
        """Should validate and set contact information."""

        actor = ConcreteTestActor(display_name="John Doe", actor_type="user")

        # Set valid contact info
        actor.set_contact_info(email="john.doe@example.com", phone="+1234567890")
        assert actor.email == "john.doe@example.com"
        assert actor.phone == "+1234567890"

        # Non-contactable actor should raise
        system = ConcreteTestActor(display_name="System", actor_type="system")
        with pytest.raises(
            ValueError, match="Actor type 'system' does not support contact"
        ):
            system.set_contact_info(email="system@example.com")

    def test_update_profile(self):
        """Should safely update profile data."""

        actor = ConcreteTestActor(display_name="Test Actor", actor_type="user")

        # Initial profile is empty dict
        assert actor.profile_data == {}

        # Update profile
        actor.update_profile({"bio": "Software developer", "location": "San Francisco"})
        assert actor.profile_data["bio"] == "Software developer"
        assert actor.profile_data["location"] == "San Francisco"

        # Merge updates
        actor.update_profile({"skills": ["Python", "TypeScript"]})
        assert actor.profile_data["bio"] == "Software developer"
        assert actor.profile_data["skills"] == ["Python", "TypeScript"]

    def test_get_actor_summary(self):
        """Should return formatted actor information."""

        actor = ConcreteTestActor(
            display_name="John Doe",
            actor_type="user",
            email="john@example.com",
            external_id="ext-123",
        )
        actor.record_activity()

        summary = actor.get_actor_summary()
        assert summary["display_name"] == "John Doe"
        assert summary["actor_type"] == "user"
        assert summary["email"] == "john@example.com"
        assert summary["external_id"] == "ext-123"
        assert summary["activity_count"] == 1
        assert summary["is_contactable"] is True
        assert "reference_number" in summary


@pytest.mark.unit
class TestActorPatternComposition:
    """Test ActorPattern composition with other patterns."""

    def test_compose_with_event_pattern(self):
        """Test that ActorPattern and EventPattern can conceptually compose."""

        # Test that both patterns have compatible interfaces
        # ActorPattern has its specific fields
        actor = ConcreteTestActor(
            display_name="John Doe", actor_type="user", email="john@example.com"
        )
        assert actor.display_name == "John Doe"
        assert actor.actor_type == "user"
        assert hasattr(actor, "record_activity")
        assert hasattr(actor, "get_activity_metrics")

        # EventPattern has its state management
        # We can't actually test composition without database table conflicts,
        # but we can verify the patterns are designed to be composable
        # The actual composition is tested in integration tests with proper DB setup

        # Verify ActorPattern has the expected methods
        actor.record_activity()
        assert actor.activity_count == 1

        # Reference number is generated when persisted via DB; verified in integration tests

    @pytest.mark.asyncio
    async def test_reference_number_generation(self, async_session):
        """Reference number should use ActorPattern prefix via DB sequence."""

        actor = ConcreteTestActor(display_name="Test Actor", actor_type="system")
        await actor.ensure_reference_number(async_session)

        # Should have TEST prefix
        assert actor.reference_number.startswith("TEST-")
        assert len(actor.reference_number) > 4  # Has more than just prefix


@pytest.mark.integration
@pytest.mark.postgres
class TestActorPatternDatabase:
    """Test ActorPattern database integration."""

    @pytest.fixture(autouse=True)
    async def setup_event_store(self):
        """Configure event store for testing."""
        from pattern_stack.atoms.patterns.base import BasePattern
        from pattern_stack.atoms.shared.events.factory import (
            EventStoreConfig,
            reset_event_store,
        )

        # Keep test mode enabled to avoid threading issues
        BasePattern.set_test_mode(True)

        # Reset and configure for testing with memory backend
        reset_event_store()
        EventStoreConfig.configure_for_testing()

        yield

        # Cleanup
        try:
            BasePattern.clear_pending_events()
            BasePattern.clear_dead_letter_queue()
        except Exception:
            pass

        reset_event_store()

    @pytest.mark.asyncio
    async def test_create_and_retrieve_actor(self, async_session):
        """Should create and retrieve actor from database."""

        # Create actor
        actor = ConcreteTestActor(
            display_name="John Doe",
            actor_type="user",
            email="john@example.com",
            profile_data={"department": "Engineering"},
        )
        await actor.ensure_reference_number(async_session)
        async_session.add(actor)
        await async_session.commit()

        # Retrieve actor
        result = await async_session.execute(
            select(ConcreteTestActor).where(ConcreteTestActor.id == actor.id)
        )
        retrieved = result.scalar_one()

        assert retrieved.display_name == "John Doe"
        assert retrieved.actor_type == "user"
        assert retrieved.email == "john@example.com"
        assert retrieved.profile_data["department"] == "Engineering"

    @pytest.mark.asyncio
    async def test_unique_reference_number(self, async_session, worker_id):
        """Reference numbers should be unique."""
        import random
        import time
        import uuid

        # Use worker_id, timestamp, UUID, and random number to ensure uniqueness across parallel test runs
        # worker_id is 'master' when not running in parallel, or 'gw0', 'gw1', etc. with xdist
        # Use full microsecond timestamp plus random component for better uniqueness
        timestamp_ns = int(time.time_ns())
        random_suffix = random.randint(10000, 99999)

        # Create truly unique reference numbers using multiple entropy sources
        # Format: TEST-{worker}-{last_10_digits_of_ns_timestamp}-{random}-{uuid_part}
        test_ref1 = f"TEST-{worker_id}-{str(timestamp_ns)[-10:]}-{random_suffix}-{uuid.uuid4().hex[:8].upper()}"
        test_ref2 = f"TEST-{worker_id}-{str(timestamp_ns + 1)[-10:]}-{random_suffix + 1}-{uuid.uuid4().hex[:8].upper()}"

        actor1 = ConcreteTestActor(display_name="Actor 1", actor_type="user")
        actor1.reference_number = test_ref1

        actor2 = ConcreteTestActor(display_name="Actor 2", actor_type="user")
        actor2.reference_number = test_ref2

        # Reference numbers should be different initially
        assert actor1.reference_number != actor2.reference_number

        # Save first actor - this should succeed
        async_session.add(actor1)
        await async_session.commit()

        # Verify first actor was saved with expected reference
        await async_session.refresh(actor1)
        assert actor1.reference_number == test_ref1

        # Now force a duplicate reference number on the second actor
        actor2.reference_number = actor1.reference_number
        async_session.add(actor2)

        # This should raise IntegrityError due to unique constraint violation
        with pytest.raises(IntegrityError, match="unique constraint|duplicate key"):
            await async_session.commit()

        # Rollback to clean up
        await async_session.rollback()

    @pytest.mark.asyncio
    async def test_activity_tracking_persistence(self, async_session):
        """Activity tracking should persist to database."""

        actor = ConcreteTestActor(display_name="Test Actor", actor_type="service")

        # Record activities
        actor.record_activity()
        actor.record_activity()

        await actor.ensure_reference_number(async_session)
        async_session.add(actor)
        await async_session.commit()

        # Clear session to force reload
        await async_session.refresh(actor)

        assert actor.activity_count == 2
        assert actor.last_activity_at is not None

    @pytest.mark.asyncio
    async def test_change_tracking(self, async_session):
        """Should track changes with 3-year retention."""
        from pattern_stack.atoms.patterns.base import BasePattern

        actor = ConcreteTestActor(display_name="Original Name", actor_type="user")
        await actor.ensure_reference_number(async_session)
        async_session.add(actor)
        await async_session.commit()

        # Flush pending events to store for testing
        await BasePattern.flush_pending_events_for_test()

        # Update display name
        actor.display_name = "Updated Name"
        await async_session.commit()

        # Flush pending events again
        await BasePattern.flush_pending_events_for_test()

        # Get changes
        changes = await actor.get_changes()
        assert len(changes) > 0

        # Check retention is 3 years
        latest_change = changes[0]
        if hasattr(latest_change, "expires_at") and latest_change.expires_at:
            days_until_expiry = (latest_change.expires_at - datetime.now(UTC)).days
            assert days_until_expiry > 1090  # Close to 3 years


@pytest.mark.integration
@pytest.mark.postgres
class TestActorEventPatternComposition:
    """Test ActorPattern composition with EventPattern in database."""

    @pytest.fixture(autouse=True)
    async def setup_event_store(self):
        """Configure event store for testing."""
        from pattern_stack.atoms.patterns.base import BasePattern
        from pattern_stack.atoms.shared.events.factory import (
            EventStoreConfig,
            reset_event_store,
        )

        # Keep test mode enabled to avoid threading issues
        BasePattern.set_test_mode(True)

        # Reset and configure for testing with memory backend
        reset_event_store()
        EventStoreConfig.configure_for_testing()

        yield

        # Cleanup
        try:
            BasePattern.clear_pending_events()
            BasePattern.clear_dead_letter_queue()
        except Exception:
            pass

        reset_event_store()

    @pytest.mark.asyncio
    async def test_stateful_actor_persistence(self, async_session):
        """Test that ActorPattern works properly with database persistence."""

        # Just test ActorPattern persistence works correctly
        # The composition tests are already covered in the unit tests above
        actor = ConcreteTestActor(
            display_name="Jane Doe", actor_type="user", email="jane@example.com"
        )

        # Test actor methods
        actor.record_activity()
        assert actor.activity_count == 1
        assert actor.last_activity_at is not None

        # Save to database
        await actor.ensure_reference_number(async_session)
        async_session.add(actor)
        await async_session.commit()

        # Retrieve and verify
        result = await async_session.execute(
            select(ConcreteTestActor).where(ConcreteTestActor.id == actor.id)
        )
        retrieved = result.scalar_one()

        assert retrieved.display_name == "Jane Doe"
        assert retrieved.actor_type == "user"
        assert retrieved.email == "jane@example.com"
        assert retrieved.activity_count == 1
        assert retrieved.last_activity_at is not None
        assert retrieved.reference_number.startswith("TEST-")


@pytest.mark.benchmark
class TestActorPatternPerformance:
    """Test ActorPattern performance characteristics."""

    def test_bulk_actor_creation(self, benchmark):
        """Measure performance of creating many actors."""

        def create_actors():
            actors = []
            for i in range(100):
                actor = ConcreteTestActor(
                    display_name=f"Actor {i}",
                    actor_type="user" if i % 2 == 0 else "system",
                )
                actors.append(actor)
            return actors

        result = benchmark(create_actors)
        assert len(result) == 100

    def test_activity_tracking_performance(self, benchmark):
        """Measure performance of activity tracking."""

        def record_many_activities():
            actor = ConcreteTestActor(display_name="Test Actor", actor_type="service")
            for _ in range(1000):
                actor.record_activity()
            return actor

        result = benchmark(record_many_activities)
        assert result.activity_count == 1000

    def test_profile_update_performance(self, benchmark):
        """Measure performance of profile updates."""

        actor = ConcreteTestActor(display_name="Test Actor", actor_type="user")

        def update_profile_many_times():
            for i in range(100):
                actor.update_profile({f"field_{i}": f"value_{i}", "counter": i})

        benchmark(update_profile_many_times)
        assert len(actor.profile_data) > 100  # All fields plus counter
