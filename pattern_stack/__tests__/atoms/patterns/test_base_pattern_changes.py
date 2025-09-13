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

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.context import ContextManager, get_current_user_id
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore
from pattern_stack.atoms.shared.events.factory import reset_event_store
from pattern_stack.atoms.shared.events.types import EventCategory


@pytest.fixture
def memory_event_store():
    """Set up memory event store for testing."""
    from pattern_stack.atoms.shared.events import factory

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


@pytest.fixture(autouse=True)
def cleanup_base_pattern():
    """Ensure BasePattern state is cleaned up after each test."""
    # Clean up context variables before test (in case previous test left them)
    from pattern_stack.atoms.patterns.context import (
        clear_current_user_id,
        clear_request_context,
    )

    clear_current_user_id()
    clear_request_context()

    yield

    # Clean up context variables after test
    clear_current_user_id()
    clear_request_context()

    # Clean up after test
    BasePattern.set_test_mode(False)  # Disable test mode
    BasePattern._reset_circuit_breaker()
    BasePattern.clear_pending_events()
    BasePattern.clear_dead_letter_queue()

    # Clear event tasks and futures
    BasePattern._event_tasks.clear()
    with BasePattern._executor_lock:
        if hasattr(BasePattern, "_active_futures"):
            BasePattern._active_futures.clear()

    # Ensure executor is properly shut down
    if BasePattern._executor is not None:
        BasePattern._shutdown_executor(timeout=1.0)
        # Reset executor to None after shutdown
        with BasePattern._executor_lock:
            BasePattern._executor = None
            BasePattern._executor_shutting_down = False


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


class TestSerializationSizeLimits:
    """Test serialization size limit enforcement."""

    def test_serialize_value_within_limit(self):
        """Values within size limit should serialize normally."""
        # Simple types should pass through
        assert BasePattern._serialize_value(None) is None
        assert BasePattern._serialize_value("test") == "test"
        assert BasePattern._serialize_value(123) == 123
        assert BasePattern._serialize_value(True) is True

        # UUID should be converted to string
        test_uuid = uuid.uuid4()
        assert BasePattern._serialize_value(test_uuid) == str(test_uuid)

        # Small dict should pass through
        small_dict = {"key": "value", "number": 42}
        assert BasePattern._serialize_value(small_dict) == small_dict

    def test_serialize_value_exceeds_limit(self, monkeypatch):
        """Values exceeding size limit should return truncation marker."""
        # Mock settings to use small limit for testing
        from pattern_stack.atoms.config.settings import Settings

        mock_settings = Settings()
        mock_settings.PATTERN_MAX_SERIALIZED_SIZE = 50  # Very small for testing

        from pattern_stack.atoms.patterns import base

        monkeypatch.setattr(base, "get_settings", lambda: mock_settings)

        # Create large value that exceeds limit
        large_string = "x" * 1000
        result = BasePattern._serialize_value(large_string)

        # Should return truncation marker
        assert result["__truncated__"] is True
        assert result["type"] == "str"
        assert result["size"] == 1002  # JSON quotes add 2 chars
        assert result["max_size"] == 50
        assert "preview" in result
        assert len(result["preview"]) <= 103  # 100 chars + "..."

    def test_serialize_complex_object_exceeds_limit(self, monkeypatch):
        """Complex objects exceeding size limit should be truncated."""
        from pattern_stack.atoms.config.settings import Settings

        mock_settings = Settings()
        mock_settings.PATTERN_MAX_SERIALIZED_SIZE = 100

        from pattern_stack.atoms.patterns import base

        monkeypatch.setattr(base, "get_settings", lambda: mock_settings)

        # Create large nested dict
        large_dict = {f"key_{i}": f"value_{i}" * 10 for i in range(100)}
        result = BasePattern._serialize_value(large_dict)

        # Should return truncation marker
        assert result["__truncated__"] is True
        assert result["type"] == "dict"
        assert result["size"] > 100
        assert result["max_size"] == 100
        assert "preview" in result

    def test_serialize_pydantic_model(self):
        """Pydantic models should serialize correctly."""
        from pydantic import BaseModel

        class TestModel(BaseModel):
            name: str
            value: int

        model = TestModel(name="test", value=42)
        result = BasePattern._serialize_value(model)

        assert result == {"name": "test", "value": 42}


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

        # Should be exactly 6 months from now using relativedelta
        from dateutil.relativedelta import relativedelta

        expected = datetime.now(UTC) + relativedelta(months=6)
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

        # Should be exactly 2 years from now using relativedelta
        from dateutil.relativedelta import relativedelta

        expected = datetime.now(UTC) + relativedelta(years=2)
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
        from pattern_stack.atoms.shared.events.types import EventData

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
        from pattern_stack.atoms.shared.events.types import EventData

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
        from pattern_stack.atoms.shared.events.types import EventData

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


@pytest.mark.unit
class TestRetentionPolicyValidation:
    """Test retention policy format validation."""

    def test_valid_retention_formats(self, memory_event_store):
        """Valid retention formats should not raise errors."""
        valid_formats = ["365d", "90D", "12m", "2y", "forever"]

        for retention in valid_formats:

            class ValidRetentionPattern(BasePattern):
                __tablename__ = f"test_valid_{uuid.uuid4().hex[:8]}"
                __abstract__ = False

                class Pattern:
                    change_retention = retention

                value = Field(str)

                def validate(self) -> None:
                    pass

            # Should not raise an exception
            assert ValidRetentionPattern._should_track_changes() is True

    def test_invalid_retention_formats(self, memory_event_store):
        """Invalid retention formats should raise ValueError."""

        # Test each invalid format individually
        with pytest.raises(ValueError, match="Invalid retention format"):

            class InvalidRetentionPattern1(BasePattern):
                __tablename__ = f"test_invalid_1_{uuid.uuid4().hex[:8]}"
                __abstract__ = False

                class Pattern:
                    change_retention = "365"  # Missing unit

                value = Field(str)

                def validate(self) -> None:
                    pass

        with pytest.raises(ValueError, match="Invalid retention format"):

            class InvalidRetentionPattern2(BasePattern):
                __tablename__ = f"test_invalid_2_{uuid.uuid4().hex[:8]}"
                __abstract__ = False

                class Pattern:
                    change_retention = "90x"  # Invalid unit

                value = Field(str)

                def validate(self) -> None:
                    pass

        with pytest.raises(ValueError, match="Invalid retention format"):

            class InvalidRetentionPattern3(BasePattern):
                __tablename__ = f"test_invalid_3_{uuid.uuid4().hex[:8]}"
                __abstract__ = False

                class Pattern:
                    change_retention = "invalid"  # Completely invalid

                value = Field(str)

                def validate(self) -> None:
                    pass

        with pytest.raises(ValueError, match="Invalid retention format"):

            class InvalidRetentionPattern4(BasePattern):
                __tablename__ = f"test_invalid_4_{uuid.uuid4().hex[:8]}"
                __abstract__ = False

                class Pattern:
                    change_retention = "2.5y"  # Decimal not supported

                value = Field(str)

                def validate(self) -> None:
                    pass


@pytest.mark.unit
class TestErrorRecoveryMechanisms:
    """Test event retry and dead letter queue functionality."""

    def test_add_to_pending_events(self, memory_event_store):
        """Events should be added to pending retry queue with metadata."""
        from pattern_stack.atoms.shared.events.types import EventData

        # Clear any existing events
        BasePattern.clear_pending_events()

        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.field_changed",
            entity_type="TestPattern",
            entity_id=uuid.uuid4(),
            field_name="test_field",
            old_value="old",
            new_value="new",
        )

        BasePattern._add_to_pending_events(event_data)

        assert BasePattern.get_pending_events_count() == 1

        pending_events = BasePattern._pending_events
        assert len(pending_events) == 1
        assert pending_events[0]["event_data"] == event_data
        assert pending_events[0]["retry_count"] == 0
        assert "next_retry_at" in pending_events[0]
        assert "first_failed_at" in pending_events[0]

    @pytest.mark.asyncio
    async def test_retry_pending_events_success(self, memory_event_store):
        """Successfully retrying events should move them out of pending queue."""
        from pattern_stack.atoms.shared.events.types import EventData

        # Clear any existing events
        BasePattern.clear_pending_events()
        BasePattern.clear_dead_letter_queue()

        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.retry_success",
            entity_type="TestPattern",
            entity_id=uuid.uuid4(),
            field_name="test_field",
            old_value="old",
            new_value="new",
        )

        # Add event to pending queue
        BasePattern._add_to_pending_events(event_data)
        assert BasePattern.get_pending_events_count() == 1

        # Set retry time to past so it's ready for retry
        BasePattern._pending_events[0]["next_retry_at"] = 0

        # Retry events
        results = await BasePattern.retry_pending_events()

        assert results["attempted"] == 1
        assert results["succeeded"] == 1
        assert results["failed"] == 0
        assert results["dead_letter"] == 0
        assert BasePattern.get_pending_events_count() == 0

    @pytest.mark.asyncio
    async def test_retry_pending_events_permanent_failure(self, memory_event_store):
        """Events exceeding max retries should move to dead letter queue."""
        from unittest.mock import patch

        from pattern_stack.atoms.shared.events.types import EventData

        # Clear any existing events
        BasePattern.clear_pending_events()
        BasePattern.clear_dead_letter_queue()

        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.permanent_failure",
            entity_type="TestPattern",
            entity_id=uuid.uuid4(),
            field_name="test_field",
            old_value="old",
            new_value="new",
        )

        # Add event to pending queue with max retry count
        pending_event = {
            "event_data": event_data,
            "retry_count": BasePattern._max_retry_attempts - 1,  # One attempt left
            "next_retry_at": 0,  # Ready for retry
            "first_failed_at": 0,
        }
        BasePattern._pending_events.append(pending_event)

        # Mock event store to always fail
        with patch.object(
            memory_event_store, "emit", side_effect=Exception("Simulated failure")
        ):
            results = await BasePattern.retry_pending_events()

        assert results["attempted"] == 1
        assert results["succeeded"] == 0
        assert results["failed"] == 0
        assert results["dead_letter"] == 1
        assert BasePattern.get_pending_events_count() == 0
        assert BasePattern.get_dead_letter_events_count() == 1

        # Check dead letter event metadata
        dead_events = BasePattern.get_dead_letter_events()
        assert len(dead_events) == 1
        assert dead_events[0]["event_data"] == event_data
        assert dead_events[0]["retry_count"] == BasePattern._max_retry_attempts
        assert "last_error" in dead_events[0]
        assert "moved_to_dead_letter_at" in dead_events[0]

    @pytest.mark.asyncio
    async def test_retry_pending_events_exponential_backoff(self, memory_event_store):
        """Failed retries should use exponential backoff."""
        import time
        from unittest.mock import patch

        from pattern_stack.atoms.shared.events.types import EventData

        # Clear any existing events
        BasePattern.clear_pending_events()

        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.exponential_backoff",
            entity_type="TestPattern",
            entity_id=uuid.uuid4(),
            field_name="test_field",
            old_value="old",
            new_value="new",
        )

        # Add event to pending queue
        pending_event = {
            "event_data": event_data,
            "retry_count": 1,  # Second attempt
            "next_retry_at": 0,  # Ready for retry
            "first_failed_at": 0,
        }
        BasePattern._pending_events.append(pending_event)

        current_time = time.time()

        # Mock event store to fail
        with (
            patch.object(
                memory_event_store, "emit", side_effect=Exception("Simulated failure")
            ),
            patch("time.time", return_value=current_time),
        ):
            results = await BasePattern.retry_pending_events()

        assert results["attempted"] == 1
        assert results["failed"] == 1
        assert BasePattern.get_pending_events_count() == 1

        # Check exponential backoff calculation
        updated_event = BasePattern._pending_events[0]
        assert updated_event["retry_count"] == 2
        expected_delay = BasePattern._retry_delay * (2**2)  # 2^retry_count
        expected_next_retry = current_time + expected_delay
        assert updated_event["next_retry_at"] == expected_next_retry

    def test_clear_queues(self, memory_event_store):
        """Queue clearing methods should work correctly."""
        from pattern_stack.atoms.shared.events.types import EventData

        # Add some test events
        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.clear_test",
            entity_type="TestPattern",
            entity_id=uuid.uuid4(),
            field_name="test_field",
            old_value="old",
            new_value="new",
        )

        # Add to pending queue
        BasePattern._add_to_pending_events(event_data)

        # Add to dead letter queue
        BasePattern._dead_letter_events.append(
            {
                "event_data": event_data,
                "retry_count": 3,
                "first_failed_at": 0,
                "moved_to_dead_letter_at": 0,
                "last_error": "Test error",
            }
        )

        assert BasePattern.get_pending_events_count() > 0
        assert BasePattern.get_dead_letter_events_count() > 0

        # Clear and verify
        pending_cleared = BasePattern.clear_pending_events()
        dead_cleared = BasePattern.clear_dead_letter_queue()

        assert pending_cleared > 0
        assert dead_cleared > 0
        assert BasePattern.get_pending_events_count() == 0
        assert BasePattern.get_dead_letter_events_count() == 0


@pytest.mark.unit
class TestCircuitBreaker:
    """Test circuit breaker functionality for event emission."""

    def test_circuit_breaker_initial_state(self):
        """Circuit breaker should start in closed state."""
        status = BasePattern.get_circuit_breaker_status()
        assert status["is_open"] is False
        assert status["failures"] == 0
        assert status["enabled"] is True

    def test_circuit_breaker_opens_after_threshold(self, monkeypatch):
        """Circuit breaker should open after reaching failure threshold."""
        from pattern_stack.atoms.config.settings import Settings

        # Mock settings with low threshold for testing
        mock_settings = Settings()
        mock_settings.PATTERN_CIRCUIT_BREAKER_ENABLED = True
        mock_settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD = 3
        mock_settings.PATTERN_CIRCUIT_BREAKER_RESET_TIME = 60

        from pattern_stack.atoms.patterns import base

        monkeypatch.setattr(base, "get_settings", lambda: mock_settings)

        # Reset circuit breaker state
        BasePattern._reset_circuit_breaker()

        # Record failures up to threshold
        BasePattern._record_circuit_failure()
        assert not BasePattern._is_circuit_open()

        BasePattern._record_circuit_failure()
        assert not BasePattern._is_circuit_open()

        BasePattern._record_circuit_failure()
        # Should now be open
        assert BasePattern._is_circuit_open()

        status = BasePattern.get_circuit_breaker_status()
        assert status["is_open"] is True
        assert status["failures"] == 3

    def test_circuit_breaker_resets_after_timeout(self, monkeypatch):
        """Circuit breaker should reset after configured timeout."""
        import time

        from pattern_stack.atoms.config.settings import Settings

        # Mock settings with short reset time (1 second for testing)
        mock_settings = Settings()
        mock_settings.PATTERN_CIRCUIT_BREAKER_ENABLED = True
        mock_settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD = 2
        mock_settings.PATTERN_CIRCUIT_BREAKER_RESET_TIME = 1  # 1 second for testing

        from pattern_stack.atoms.patterns import base

        monkeypatch.setattr(base, "get_settings", lambda: mock_settings)

        # Reset and open circuit breaker
        BasePattern._reset_circuit_breaker()
        BasePattern._record_circuit_failure()
        BasePattern._record_circuit_failure()

        assert BasePattern._is_circuit_open()

        # Manually advance the open time to simulate timeout
        # This avoids actual sleep which might cause issues in CI
        with BasePattern._circuit_breaker_lock:
            BasePattern._circuit_breaker_open_time = (
                time.time() - 2
            )  # Set to 2 seconds ago

        # Should now be closed
        assert not BasePattern._is_circuit_open()

        # State should be reset
        status = BasePattern.get_circuit_breaker_status()
        assert status["failures"] == 0

    def test_circuit_breaker_success_reduces_failures(self, monkeypatch):
        """Successful operations should reduce failure count."""
        from pattern_stack.atoms.config.settings import Settings

        mock_settings = Settings()
        mock_settings.PATTERN_CIRCUIT_BREAKER_ENABLED = True
        mock_settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD = 5

        from pattern_stack.atoms.patterns import base

        monkeypatch.setattr(base, "get_settings", lambda: mock_settings)

        # Reset and add some failures
        BasePattern._reset_circuit_breaker()
        BasePattern._record_circuit_failure()
        BasePattern._record_circuit_failure()

        status = BasePattern.get_circuit_breaker_status()
        assert status["failures"] == 2

        # Success should reduce count
        BasePattern._record_circuit_success()
        status = BasePattern.get_circuit_breaker_status()
        assert status["failures"] == 1

        # Another success
        BasePattern._record_circuit_success()
        status = BasePattern.get_circuit_breaker_status()
        assert status["failures"] == 0

        # Shouldn't go below 0
        BasePattern._record_circuit_success()
        status = BasePattern.get_circuit_breaker_status()
        assert status["failures"] == 0

    def test_circuit_breaker_disabled(self, monkeypatch):
        """Circuit breaker should not affect operations when disabled."""
        from pattern_stack.atoms.config.settings import Settings

        mock_settings = Settings()
        mock_settings.PATTERN_CIRCUIT_BREAKER_ENABLED = False
        mock_settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD = 1  # Very low threshold

        from pattern_stack.atoms.patterns import base

        monkeypatch.setattr(base, "get_settings", lambda: mock_settings)

        # Reset state
        BasePattern._reset_circuit_breaker()

        # Record many failures
        for _ in range(10):
            BasePattern._record_circuit_failure()

        # Should still be closed since disabled
        assert not BasePattern._is_circuit_open()

        status = BasePattern.get_circuit_breaker_status()
        assert status["enabled"] is False
        assert status["is_open"] is False

    async def test_retry_with_circuit_breaker_open(
        self, memory_event_store, monkeypatch
    ):
        """Retry should skip when circuit breaker is open."""
        from pattern_stack.atoms.config.settings import Settings
        from pattern_stack.atoms.shared.events.types import EventData

        # Mock settings with circuit breaker that's already open
        mock_settings = Settings()
        mock_settings.PATTERN_CIRCUIT_BREAKER_ENABLED = True
        mock_settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD = 1
        mock_settings.PATTERN_CIRCUIT_BREAKER_RESET_TIME = 3600  # Long reset time

        from pattern_stack.atoms.patterns import base

        monkeypatch.setattr(base, "get_settings", lambda: mock_settings)

        # Open the circuit breaker
        BasePattern._reset_circuit_breaker()
        BasePattern._record_circuit_failure()

        # Add pending events
        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.circuit_breaker",
            entity_type="TestPattern",
            entity_id=uuid.uuid4(),
            field_name="test_field",
            old_value="old",
            new_value="new",
        )

        BasePattern._add_to_pending_events(event_data)

        # Try retry - should skip due to circuit breaker
        results = await BasePattern.retry_pending_events()

        assert results["attempted"] == 0
        assert results["circuit_skipped"] == 1
        assert BasePattern.get_pending_events_count() == 1  # Event still pending

    async def test_retry_stops_when_circuit_opens(
        self, memory_event_store, monkeypatch
    ):
        """Retry should stop processing when circuit opens during retry."""
        from unittest.mock import patch

        from pattern_stack.atoms.config.settings import Settings
        from pattern_stack.atoms.shared.events.types import EventData

        # Mock settings
        mock_settings = Settings()
        mock_settings.PATTERN_CIRCUIT_BREAKER_ENABLED = True
        mock_settings.PATTERN_CIRCUIT_BREAKER_THRESHOLD = 2

        from pattern_stack.atoms.patterns import base

        monkeypatch.setattr(base, "get_settings", lambda: mock_settings)

        # Reset circuit breaker
        BasePattern._reset_circuit_breaker()

        # Add multiple pending events (use proper locking)
        with BasePattern._pending_events_lock:
            for i in range(5):
                event_data = EventData(
                    event_category=EventCategory.CHANGE,
                    event_type=f"test.circuit_{i}",
                    entity_type="TestPattern",
                    entity_id=uuid.uuid4(),
                    field_name=f"field_{i}",
                    old_value="old",
                    new_value="new",
                )
                BasePattern._pending_events.append(
                    {
                        "event_data": event_data,
                        "retry_count": 0,
                        "next_retry_at": 0,  # Ready for immediate retry
                        "first_failed_at": 0,
                    }
                )

        # Mock emit to fail and trigger circuit breaker
        call_count = 0

        async def failing_emit(event_data):
            nonlocal call_count
            call_count += 1
            raise Exception("Test failure")

        with patch.object(memory_event_store, "emit", side_effect=failing_emit):
            results = await BasePattern.retry_pending_events()

        # Should have attempted 2 (threshold), then stopped
        assert results["attempted"] == 2
        assert results["circuit_skipped"] == 3  # Remaining 3 events skipped
        assert BasePattern._is_circuit_open()


@pytest.mark.unit
class TestContextValidation:
    """Test context validation and audit logging."""

    def test_valid_uuid_string(self):
        """Valid UUID strings should be accepted and converted."""
        from pattern_stack.atoms.patterns.context import (
            get_current_user_id,
            set_current_user_id,
        )

        test_uuid_str = str(uuid.uuid4())
        set_current_user_id(test_uuid_str)

        current_id = get_current_user_id()
        assert isinstance(current_id, UUID)
        assert str(current_id) == test_uuid_str

    def test_valid_uuid_object(self):
        """Valid UUID objects should be accepted."""
        from pattern_stack.atoms.patterns.context import (
            get_current_user_id,
            set_current_user_id,
        )

        test_uuid = uuid.uuid4()
        set_current_user_id(test_uuid)

        assert get_current_user_id() == test_uuid

    def test_none_user_id(self):
        """None should be accepted for anonymous users."""
        from pattern_stack.atoms.patterns.context import (
            get_current_user_id,
            set_current_user_id,
        )

        set_current_user_id(None)
        assert get_current_user_id() is None

    def test_invalid_uuid_format(self):
        """Invalid UUID formats should raise ValueError."""
        from pattern_stack.atoms.patterns.context import set_current_user_id

        invalid_uuids = ["not-a-uuid", "12345", 12345, [], {}]

        for invalid_uuid in invalid_uuids:
            with pytest.raises(ValueError, match="user_id must be a valid UUID"):
                set_current_user_id(invalid_uuid)

    def test_audit_logging(self, caplog):
        """Context changes should be audit logged."""
        import logging

        from pattern_stack.atoms.patterns.context import (
            clear_current_user_id,
            set_current_user_id,
        )

        with caplog.at_level(
            logging.DEBUG
        ):  # Changed to DEBUG since that's the default now
            user1 = uuid.uuid4()
            user2 = uuid.uuid4()

            # Clear any previous user first
            clear_current_user_id()
            caplog.clear()  # Clear any previous logs

            # Set initial user
            set_current_user_id(user1)
            assert f"User context set: {user1}" in caplog.text

            # Change user
            set_current_user_id(user2)
            assert f"User context changed: {user1} -> {user2}" in caplog.text

            # Clear user
            clear_current_user_id()
            assert f"User context cleared (was: {user2})" in caplog.text
