"""Test change tracking functionality in BasePattern.

This test suite validates that BasePattern correctly tracks field-level
changes for all patterns, providing universal audit trail functionality.
"""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import ClassVar
from uuid import UUID

import pytest

from pattern_stack.atoms.events.backends.memory import MemoryEventStore
from pattern_stack.atoms.events.factory import reset_event_store
from pattern_stack.atoms.events.types import EventCategory
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.context import ContextManager, get_current_user_id
from pattern_stack.atoms.patterns.fields import Field


@pytest.fixture
def memory_event_store():
    """Set up memory event store for testing."""
    from pattern_stack.atoms.events import factory

    # Reset any existing store
    reset_event_store()

    # Set up memory store
    store = MemoryEventStore()
    factory._event_store = store

    yield store

    # Clean up
    reset_event_store()


@pytest.fixture
def test_user_id() -> UUID:
    """Generate a test user ID."""
    return uuid.uuid4()


class TestChangeTrackingConfiguration:
    """Test Pattern configuration for change tracking."""

    def test_default_tracking_enabled(self, memory_event_store):
        """By default, change tracking should be enabled."""

        class DefaultPattern(BasePattern):
            __tablename__ = f"test_default_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            value = Field(str)

            def validate(self) -> None:
                pass

        assert DefaultPattern._should_track_changes() is True

    def test_disable_tracking(self, memory_event_store):
        """Change tracking can be disabled via Pattern config."""

        class NoTrackingPattern(BasePattern):
            __tablename__ = f"test_no_track_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                track_changes = False

            value = Field(str)

            def validate(self) -> None:
                pass

        assert NoTrackingPattern._should_track_changes() is False

    def test_field_selection(self, memory_event_store):
        """Specific fields can be selected for tracking."""

        class SelectivePattern(BasePattern):
            __tablename__ = f"test_selective_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                track_changes_fields: ClassVar = ["important_field"]

            important_field = Field(str)
            untracked_field = Field(str)

            def validate(self) -> None:
                pass

        tracked = SelectivePattern._get_tracked_fields()
        assert "important_field" in tracked
        assert "untracked_field" not in tracked

    def test_field_exclusion(self, memory_event_store):
        """Specific fields can be excluded from tracking."""

        class ExclusionPattern(BasePattern):
            __tablename__ = f"test_exclusion_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                track_changes_exclude: ClassVar = ["secret_field", "updated_at"]

            public_field = Field(str)
            secret_field = Field(str)

            def validate(self) -> None:
                pass

        tracked = ExclusionPattern._get_tracked_fields()
        assert "public_field" in tracked
        assert "secret_field" not in tracked
        assert "updated_at" not in tracked


class TestValueSerialization:
    """Test serialization of different value types."""

    def test_primitive_serialization(self):
        """Primitive types should pass through unchanged."""
        assert BasePattern._serialize_value(None) is None
        assert BasePattern._serialize_value("text") == "text"
        assert BasePattern._serialize_value(42) == 42
        assert BasePattern._serialize_value(3.14) == 3.14
        assert BasePattern._serialize_value(True) is True

    def test_uuid_serialization(self):
        """UUIDs should be converted to strings."""
        test_uuid = uuid.uuid4()
        assert BasePattern._serialize_value(test_uuid) == str(test_uuid)

    def test_datetime_serialization(self):
        """Datetimes should be converted to ISO format."""
        dt = datetime(2024, 1, 15, 10, 30, 45, tzinfo=UTC)
        assert BasePattern._serialize_value(dt) == "2024-01-15T10:30:45+00:00"

    def test_decimal_serialization(self):
        """Decimals should be converted to floats."""
        dec = Decimal("19.99")
        assert BasePattern._serialize_value(dec) == 19.99

    def test_complex_object_serialization(self):
        """Complex objects should be converted to dicts or strings."""

        class CustomObject:
            def __init__(self):
                self.public = "visible"
                self._private = "hidden"

        obj = CustomObject()
        serialized = BasePattern._serialize_value(obj)
        assert isinstance(serialized, dict)
        assert serialized["public"] == "visible"
        assert "_private" not in serialized


class TestRetentionPolicyParsing:
    """Test retention policy parsing."""

    def test_parse_days(self):
        """Days retention should be parsed correctly."""

        class DaysPattern(BasePattern):
            __tablename__ = f"test_days_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                change_retention = "90d"

            def validate(self) -> None:
                pass

        expiry = DaysPattern._calculate_event_expiry()
        assert expiry is not None

        # Should be approximately 90 days from now
        expected = datetime.now(UTC) + timedelta(days=90)
        diff = abs((expiry - expected).total_seconds())
        assert diff < 60  # Within 1 minute tolerance

    def test_parse_months(self):
        """Months retention should be parsed correctly."""

        class MonthsPattern(BasePattern):
            __tablename__ = f"test_months_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                change_retention = "6m"

            def validate(self) -> None:
                pass

        expiry = MonthsPattern._calculate_event_expiry()
        assert expiry is not None

        # Should be approximately 180 days from now (6 * 30)
        expected = datetime.now(UTC) + timedelta(days=180)
        diff = abs((expiry - expected).total_seconds())
        assert diff < 60

    def test_parse_years(self):
        """Years retention should be parsed correctly."""

        class YearsPattern(BasePattern):
            __tablename__ = f"test_years_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                change_retention = "2y"

            def validate(self) -> None:
                pass

        expiry = YearsPattern._calculate_event_expiry()
        assert expiry is not None

        # Should be approximately 730 days from now (2 * 365)
        expected = datetime.now(UTC) + timedelta(days=730)
        diff = abs((expiry - expected).total_seconds())
        assert diff < 60

    def test_forever_retention(self):
        """Forever retention should return None expiry."""

        class ForeverPattern(BasePattern):
            __tablename__ = f"test_forever_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                change_retention = "forever"

            def validate(self) -> None:
                pass

        expiry = ForeverPattern._calculate_event_expiry()
        assert expiry is None


@pytest.mark.asyncio
class TestChangeDetection:
    """Test actual change detection and event emission."""

    async def test_creation_tracking(self, memory_event_store, test_user_id):
        """Entity creation should be tracked."""

        # Skip this test as it requires actual database session
        # The functionality is tested in integration tests
        pytest.skip("Requires database session for SQLAlchemy events")

    async def test_update_tracking(self, memory_event_store, test_user_id):
        """Field updates should be tracked."""

        # Skip this test as it requires actual database session
        # The functionality is tested in integration tests
        pytest.skip("Requires database session for SQLAlchemy events")

    async def test_deletion_tracking(self, memory_event_store, test_user_id):
        """Entity deletion should be tracked."""

        # Skip this test as it requires actual database session
        # The functionality is tested in integration tests
        pytest.skip("Requires database session for SQLAlchemy events")


@pytest.mark.asyncio
class TestQueryMethods:
    """Test query methods for retrieving change history."""

    async def test_get_changes(self, memory_event_store, test_user_id):
        """get_changes should return entity's change history."""

        class QueryPattern(BasePattern):
            __tablename__ = f"test_query_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            value = Field(str)

            def validate(self) -> None:
                pass

        entity = QueryPattern()
        entity.id = uuid.uuid4()

        # Manually emit some test events
        from pattern_stack.atoms.events.types import EventData

        await memory_event_store.emit(
            EventData(
                event_category=EventCategory.CHANGE,
                event_type="querypattern.value_changed",
                entity_type="QueryPattern",
                entity_id=entity.id,
                field_name="value",
                old_value="old",
                new_value="new",
                user_id=test_user_id,
            )
        )

        # Query changes
        changes = await entity.get_changes()

        assert len(changes) == 1
        assert changes[0].field_name == "value"
        assert changes[0].old_value == "old"
        assert changes[0].new_value == "new"

    async def test_get_field_history(self, memory_event_store, test_user_id):
        """get_field_history should return specific field's history."""

        class HistoryPattern(BasePattern):
            __tablename__ = f"test_history_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            price = Field(Decimal)

            def validate(self) -> None:
                pass

        entity = HistoryPattern()
        entity.id = uuid.uuid4()

        # Emit multiple price changes
        from pattern_stack.atoms.events.types import EventData

        for i, (old, new) in enumerate([(10.0, 15.0), (15.0, 20.0), (20.0, 18.0)]):
            await memory_event_store.emit(
                EventData(
                    event_category=EventCategory.CHANGE,
                    event_type="historypattern.price_changed",
                    entity_type="HistoryPattern",
                    entity_id=entity.id,
                    field_name="price",
                    old_value=old,
                    new_value=new,
                    user_id=test_user_id,
                    timestamp=datetime.now(UTC) + timedelta(minutes=i),
                )
            )

        # Query field history
        history = await entity.get_field_history("price")

        assert len(history) == 3
        # Events are returned in descending order by default
        assert history[2]["old_value"] == 10.0
        assert history[2]["new_value"] == 15.0
        assert history[0]["old_value"] == 20.0
        assert history[0]["new_value"] == 18.0

    async def test_get_last_modified_fields(self, memory_event_store, test_user_id):
        """get_last_modified_fields should return last modification times."""

        class ModifiedPattern(BasePattern):
            __tablename__ = f"test_modified_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            field1 = Field(str)
            field2 = Field(str)

            def validate(self) -> None:
                pass

        entity = ModifiedPattern()
        entity.id = uuid.uuid4()

        # Emit changes at different times
        from pattern_stack.atoms.events.types import EventData

        time1 = datetime.now(UTC)
        time2 = time1 + timedelta(minutes=5)

        await memory_event_store.emit(
            EventData(
                event_category=EventCategory.CHANGE,
                event_type="modifiedpattern.field1_changed",
                entity_type="ModifiedPattern",
                entity_id=entity.id,
                field_name="field1",
                old_value="a",
                new_value="b",
                timestamp=time1,
            )
        )

        await memory_event_store.emit(
            EventData(
                event_category=EventCategory.CHANGE,
                event_type="modifiedpattern.field2_changed",
                entity_type="ModifiedPattern",
                entity_id=entity.id,
                field_name="field2",
                old_value="x",
                new_value="y",
                timestamp=time2,
            )
        )

        # Query last modified times
        last_modified = await entity.get_last_modified_fields()

        assert "field1" in last_modified
        assert "field2" in last_modified
        assert last_modified["field1"] == time1
        assert last_modified["field2"] == time2


class TestContextManagement:
    """Test user context management."""

    def test_context_manager(self, test_user_id):
        """ContextManager should set and restore context."""

        # Initially no user
        assert get_current_user_id() is None

        # Set user via context manager
        with ContextManager(user_id=test_user_id):
            assert get_current_user_id() == test_user_id

            # Nested context
            other_user = uuid.uuid4()
            with ContextManager(user_id=other_user):
                assert get_current_user_id() == other_user

            # Back to first user
            assert get_current_user_id() == test_user_id

        # Context cleared
        assert get_current_user_id() is None

    def test_request_context(self):
        """Request context should be managed correctly."""
        from pattern_stack.atoms.patterns.context import (
            get_request_context,
        )

        context_data = {"ip": "192.168.1.1", "user_agent": "TestAgent"}

        with ContextManager(request_context=context_data):
            assert get_request_context() == context_data

        assert get_request_context() is None
