"""Tests for PolymorphicService.

This module tests type-discriminated model services with:
- Type schema registration and validation
- create_typed with dict and Pydantic inputs
- Type mismatch detection
- bulk_create_typed
- list_by_type, count_by_type, get_all_by_type
- Lifecycle event emission with type metadata
- Error handling
"""

# mypy: disable-error-code="no-untyped-def,arg-type"
# Note: Test file uses flexible typing patterns for test data

from datetime import datetime
from typing import Any, ClassVar
from uuid import uuid4

import pytest
from pydantic import BaseModel, ValidationError

from pattern_stack.atoms.patterns import BasePattern, Field
from pattern_stack.atoms.patterns.context import ContextManager
from pattern_stack.atoms.patterns.services.polymorphic import PolymorphicService
from pattern_stack.atoms.shared.events import (
    EventCategory,
    EventFilters,
)


@pytest.fixture
def test_user_id():
    """Fixture providing a test user ID."""
    return uuid4()


@pytest.fixture
def user_context(test_user_id):
    """Fixture that sets up user context for tests."""
    with ContextManager(user_id=test_user_id):
        yield test_user_id


@pytest.fixture
def memory_event_store():
    """Set up memory event store for testing."""
    from pattern_stack.atoms.shared.events import factory
    from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

    # Reset factory to use memory backend
    factory.reset_event_store()
    factory._event_store = MemoryEventStore()
    yield factory._event_store

    # Cleanup
    factory.reset_event_store()


# ============================================================================
# Test Models and Schemas
# ============================================================================


class TestActivity(BasePattern):
    """Test model for polymorphic activities."""

    __tablename__ = "test_activities_polymorphic"

    type = Field(str, required=True, max_length=50)
    title = Field(str, required=True, max_length=200)
    description = Field(str, nullable=True)
    deleted_at = Field(datetime, nullable=True)

    # Type-specific fields
    phone_number = Field(str, nullable=True, max_length=20)  # For voice type
    email_address = Field(str, nullable=True, max_length=255)  # For email type
    message = Field(str, nullable=True)  # For text type

    class Pattern:
        entity = "activity"


class VoiceActivityCreate(BaseModel):
    """Schema for creating voice activities."""

    title: str
    phone_number: str
    description: str | None = None


class EmailActivityCreate(BaseModel):
    """Schema for creating email activities."""

    title: str
    email_address: str
    description: str | None = None


class TextActivityCreate(BaseModel):
    """Schema for creating text activities."""

    title: str
    message: str
    description: str | None = None


class ActivityUpdate(BaseModel):
    """Schema for updating activities."""

    title: str | None = None
    description: str | None = None


class ActivityService(PolymorphicService[TestActivity, Any, ActivityUpdate]):
    """Service for polymorphic activities."""

    model = TestActivity
    type_schemas: ClassVar[dict[str, type[BaseModel]]] = {
        "voice": VoiceActivityCreate,
        "email": EmailActivityCreate,
        "text": TextActivityCreate,
    }
    type_field: ClassVar[str] = "type"


# ============================================================================
# Test Type Schema Registration and Validation
# ============================================================================


class TestTypeSchemaRegistration:
    """Test type schema registration and introspection."""

    @pytest.mark.unit
    def test_get_supported_types(self):
        """Test getting list of supported types."""
        service = ActivityService()
        types = service.get_supported_types()

        assert len(types) == 3
        assert "voice" in types
        assert "email" in types
        assert "text" in types

    @pytest.mark.unit
    def test_get_schema_for_type(self):
        """Test getting schema class for a type."""
        service = ActivityService()

        voice_schema = service.get_schema_for_type("voice")
        assert voice_schema == VoiceActivityCreate

        email_schema = service.get_schema_for_type("email")
        assert email_schema == EmailActivityCreate

        text_schema = service.get_schema_for_type("text")
        assert text_schema == TextActivityCreate

    @pytest.mark.unit
    def test_get_schema_for_unknown_type(self):
        """Test getting schema for unknown type raises ValueError."""
        service = ActivityService()

        with pytest.raises(ValueError, match="Unknown type 'sms'"):
            service.get_schema_for_type("sms")

    @pytest.mark.unit
    def test_validate_type_valid_data(self):
        """Test validate_type with valid data."""
        service = ActivityService()

        # Valid voice data
        data = {"title": "Call with client", "phone_number": "+1234567890"}
        validated = service.validate_type("voice", data)

        assert isinstance(validated, VoiceActivityCreate)
        assert validated.title == "Call with client"
        assert validated.phone_number == "+1234567890"

    @pytest.mark.unit
    def test_validate_type_invalid_data(self):
        """Test validate_type with invalid data raises ValidationError."""
        service = ActivityService()

        # Missing required field
        data = {"title": "Call with client"}  # Missing phone_number

        with pytest.raises(ValidationError):
            service.validate_type("voice", data)

    @pytest.mark.unit
    def test_validate_type_unknown_type(self):
        """Test validate_type with unknown type raises ValueError."""
        service = ActivityService()

        with pytest.raises(ValueError, match="Unknown type 'sms'"):
            service.validate_type("sms", {"title": "SMS"})


# ============================================================================
# Test create_typed
# ============================================================================


class TestCreateTyped:
    """Test create_typed method."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_typed_with_dict(self, async_session, user_context):
        """Test create_typed with dict input."""
        service = ActivityService()

        data = {
            "title": "Call with client",
            "phone_number": "+1234567890",
            "description": "Discussed project requirements",
        }

        activity = await service.create_typed(async_session, "voice", data)

        assert activity.id is not None
        assert activity.type == "voice"
        assert activity.title == "Call with client"
        assert activity.phone_number == "+1234567890"
        assert activity.description == "Discussed project requirements"

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_typed_with_schema(self, async_session, user_context):
        """Test create_typed with Pydantic schema input."""
        service = ActivityService()

        schema = VoiceActivityCreate(
            title="Call with client",
            phone_number="+1234567890",
            description="Discussed project requirements",
        )

        activity = await service.create_typed(async_session, "voice", schema)

        assert activity.id is not None
        assert activity.type == "voice"
        assert activity.title == "Call with client"
        assert activity.phone_number == "+1234567890"

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_typed_sets_type_field(self, async_session, user_context):
        """Test create_typed automatically sets type field."""
        service = ActivityService()

        # Data without type field
        data = {"title": "Send email", "email_address": "client@example.com"}

        activity = await service.create_typed(async_session, "email", data)

        # Type should be set automatically
        assert activity.type == "email"

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_typed_unknown_type(self, async_session):
        """Test create_typed with unknown type raises ValueError."""
        service = ActivityService()

        data = {"title": "SMS message"}

        with pytest.raises(ValueError, match="Unknown type 'sms'"):
            await service.create_typed(async_session, "sms", data)

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_typed_wrong_schema_type(self, async_session, user_context):
        """Test create_typed with wrong schema type raises TypeError."""
        service = ActivityService()

        # Trying to use EmailActivityCreate for voice type
        schema = EmailActivityCreate(
            title="Send email",
            email_address="client@example.com",
        )

        with pytest.raises(TypeError, match="Schema type mismatch"):
            await service.create_typed(async_session, "voice", schema)

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_typed_emits_lifecycle_event(
        self, async_session, user_context, memory_event_store
    ):
        """Test create_typed emits lifecycle event with type metadata."""
        service = ActivityService()
        event_store = memory_event_store

        data = {"title": "Call with client", "phone_number": "+1234567890"}
        activity = await service.create_typed(async_session, "voice", data)

        # Query for lifecycle event
        filters = EventFilters(
            event_category=EventCategory.LIFECYCLE,
            event_type="activity.created",
            entity_id=activity.id,
            limit=10,
        )
        events = await event_store.query(filters)

        assert len(events) == 1
        event = events[0]

        # Verify event includes type in metadata
        assert "type" in event.metadata
        assert event.metadata["type"] == "voice"

        # Verify snapshot
        assert "snapshot" in event.metadata
        snapshot = event.metadata["snapshot"]
        assert snapshot["title"] == "Call with client"
        assert snapshot["phone_number"] == "+1234567890"


# ============================================================================
# Test Type Mismatch Detection
# ============================================================================


class TestTypeMismatchDetection:
    """Test type mismatch detection in create_typed."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_type_mismatch_in_dict(self, async_session):
        """Test type mismatch when data dict has different type."""
        service = ActivityService()

        # Data says type='text' but we're creating 'voice'
        data = {
            "type": "text",
            "title": "Call with client",
            "phone_number": "+1234567890",
        }

        with pytest.raises(
            ValueError,
            match=r"Type mismatch: data has type='text' but type_value='voice'",
        ):
            await service.create_typed(async_session, "voice", data)

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_type_match_in_dict_allowed(self, async_session, user_context):
        """Test matching type in data dict is allowed."""
        service = ActivityService()

        # Data has matching type - should work
        data = {
            "type": "voice",
            "title": "Call with client",
            "phone_number": "+1234567890",
        }

        activity = await service.create_typed(async_session, "voice", data)

        assert activity.type == "voice"
        assert activity.title == "Call with client"


# ============================================================================
# Test bulk_create_typed
# ============================================================================


class TestBulkCreateTyped:
    """Test bulk_create_typed method."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_typed_mixed_types(self, async_session, user_context):
        """Test bulk_create_typed with multiple types."""
        service = ActivityService()

        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("email", {"title": "Email 1", "email_address": "user1@example.com"}),
            ("text", {"title": "Text 1", "message": "Hello"}),
            ("voice", {"title": "Call 2", "phone_number": "+2222222222"}),
        ]

        activities = await service.bulk_create_typed(async_session, items)

        assert len(activities) == 4
        assert activities[0].type == "voice"
        assert activities[0].phone_number == "+1111111111"
        assert activities[1].type == "email"
        assert activities[1].email_address == "user1@example.com"
        assert activities[2].type == "text"
        assert activities[2].message == "Hello"
        assert activities[3].type == "voice"
        assert activities[3].phone_number == "+2222222222"

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_typed_with_schemas(self, async_session, user_context):
        """Test bulk_create_typed with Pydantic schema inputs."""
        service = ActivityService()

        items = [
            ("voice", VoiceActivityCreate(title="Call 1", phone_number="+1111111111")),
            (
                "email",
                EmailActivityCreate(title="Email 1", email_address="user1@example.com"),
            ),
        ]

        activities = await service.bulk_create_typed(async_session, items)

        assert len(activities) == 2
        assert activities[0].type == "voice"
        assert activities[1].type == "email"

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_typed_empty_list(self, async_session):
        """Test bulk_create_typed with empty list returns empty list."""
        service = ActivityService()

        activities = await service.bulk_create_typed(async_session, [])

        assert activities == []

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_typed_emits_events(
        self, async_session, user_context, memory_event_store
    ):
        """Test bulk_create_typed emits lifecycle events by default."""
        service = ActivityService()
        event_store = memory_event_store

        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("email", {"title": "Email 1", "email_address": "user1@example.com"}),
        ]

        activities = await service.bulk_create_typed(async_session, items)

        # Should have 2 events
        all_events = []
        for activity in activities:
            filters = EventFilters(
                event_category=EventCategory.LIFECYCLE,
                event_type="activity.created",
                entity_id=activity.id,
                limit=10,
            )
            events = await event_store.query(filters)
            all_events.extend(events)

        assert len(all_events) == 2

        # Verify type metadata
        assert all_events[0].metadata["type"] == "voice"
        assert all_events[1].metadata["type"] == "email"

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_typed_suppress_events(
        self, async_session, memory_event_store
    ):
        """Test bulk_create_typed with suppress_events=True."""
        service = ActivityService()
        event_store = memory_event_store

        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("email", {"title": "Email 1", "email_address": "user1@example.com"}),
        ]

        activities = await service.bulk_create_typed(
            async_session, items, suppress_events=True
        )

        # Should have 0 events
        all_events = []
        for activity in activities:
            filters = EventFilters(
                event_category=EventCategory.LIFECYCLE,
                entity_id=activity.id,
                limit=10,
            )
            events = await event_store.query(filters)
            all_events.extend(events)

        assert len(all_events) == 0

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_typed_unknown_type(self, async_session):
        """Test bulk_create_typed with unknown type raises ValueError."""
        service = ActivityService()

        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("sms", {"title": "SMS 1", "message": "Hello"}),  # Unknown type
        ]

        with pytest.raises(ValueError, match="Unknown type 'sms'"):
            await service.bulk_create_typed(async_session, items)

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_typed_type_mismatch(self, async_session):
        """Test bulk_create_typed with type mismatch raises ValueError."""
        service = ActivityService()

        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            (
                "email",
                {
                    "type": "text",
                    "title": "Email 1",
                    "email_address": "user@example.com",
                },
            ),  # Type mismatch
        ]

        with pytest.raises(ValueError, match="Type mismatch"):
            await service.bulk_create_typed(async_session, items)


# ============================================================================
# Test list_by_type
# ============================================================================


class TestListByType:
    """Test list_by_type method."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_by_type_basic(self, async_session, user_context):
        """Test list_by_type returns only matching type."""
        service = ActivityService()

        # Create mixed activities
        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("email", {"title": "Email 1", "email_address": "user1@example.com"}),
            ("voice", {"title": "Call 2", "phone_number": "+2222222222"}),
            ("text", {"title": "Text 1", "message": "Hello"}),
        ]
        await service.bulk_create_typed(async_session, items)

        # List only voice activities
        voice_activities, total = await service.list_by_type(async_session, "voice")

        assert total == 2
        assert len(voice_activities) == 2
        assert all(a.type == "voice" for a in voice_activities)

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_by_type_pagination(self, async_session, user_context):
        """Test list_by_type with pagination."""
        service = ActivityService()

        # Create 5 voice activities
        items = [
            ("voice", {"title": f"Call {i}", "phone_number": f"+{i:010d}"})
            for i in range(5)
        ]
        await service.bulk_create_typed(async_session, items)

        # Get first page
        page1, total = await service.list_by_type(
            async_session, "voice", offset=0, limit=2
        )

        assert total == 5
        assert len(page1) == 2

        # Get second page
        page2, _ = await service.list_by_type(async_session, "voice", offset=2, limit=2)

        assert len(page2) == 2

        # Verify no overlap
        page1_ids = {a.id for a in page1}
        page2_ids = {a.id for a in page2}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_by_type_with_filters(self, async_session, user_context):
        """Test list_by_type with additional filters."""
        service = ActivityService()

        # Create voice activities with different titles
        items = [
            ("voice", {"title": "Important call", "phone_number": "+1111111111"}),
            ("voice", {"title": "Regular call", "phone_number": "+2222222222"}),
            ("voice", {"title": "Important call", "phone_number": "+3333333333"}),
        ]
        await service.bulk_create_typed(async_session, items)

        # Filter by title
        activities, total = await service.list_by_type(
            async_session, "voice", filters={"title": "Important call"}
        )

        assert total == 2
        assert len(activities) == 2
        assert all(a.title == "Important call" for a in activities)

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_by_type_excludes_deleted(self, async_session, user_context):
        """Test list_by_type excludes soft-deleted records."""
        service = ActivityService()

        # Create and delete one activity
        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("voice", {"title": "Call 2", "phone_number": "+2222222222"}),
        ]
        activities = await service.bulk_create_typed(async_session, items)

        # Soft delete first activity
        await service.delete(async_session, activities[0].id, soft=True)

        # List should exclude deleted
        voice_activities, total = await service.list_by_type(
            async_session, "voice", exclude_deleted=True
        )

        assert total == 1
        assert len(voice_activities) == 1
        assert voice_activities[0].id == activities[1].id

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_by_type_unknown_type(self, async_session):
        """Test list_by_type with unknown type raises ValueError."""
        service = ActivityService()

        with pytest.raises(ValueError, match="Unknown type 'sms'"):
            await service.list_by_type(async_session, "sms")


# ============================================================================
# Test count_by_type
# ============================================================================


class TestCountByType:
    """Test count_by_type method."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_count_by_type_basic(self, async_session, user_context):
        """Test count_by_type returns correct count."""
        service = ActivityService()

        # Create mixed activities
        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("email", {"title": "Email 1", "email_address": "user1@example.com"}),
            ("voice", {"title": "Call 2", "phone_number": "+2222222222"}),
            ("voice", {"title": "Call 3", "phone_number": "+3333333333"}),
        ]
        await service.bulk_create_typed(async_session, items)

        # Count voice activities
        count = await service.count_by_type(async_session, "voice")

        assert count == 3

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_count_by_type_with_filters(self, async_session, user_context):
        """Test count_by_type with filters."""
        service = ActivityService()

        # Create voice activities with different titles
        items = [
            ("voice", {"title": "Important call", "phone_number": "+1111111111"}),
            ("voice", {"title": "Regular call", "phone_number": "+2222222222"}),
            ("voice", {"title": "Important call", "phone_number": "+3333333333"}),
        ]
        await service.bulk_create_typed(async_session, items)

        # Count with filter
        count = await service.count_by_type(
            async_session, "voice", title="Important call"
        )

        assert count == 2

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_count_by_type_excludes_deleted(self, async_session, user_context):
        """Test count_by_type excludes soft-deleted records."""
        service = ActivityService()

        # Create and delete one activity
        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("voice", {"title": "Call 2", "phone_number": "+2222222222"}),
        ]
        activities = await service.bulk_create_typed(async_session, items)

        # Soft delete first activity
        await service.delete(async_session, activities[0].id, soft=True)

        # Count should exclude deleted
        count = await service.count_by_type(async_session, "voice")

        assert count == 1

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_count_by_type_unknown_type(self, async_session):
        """Test count_by_type with unknown type raises ValueError."""
        service = ActivityService()

        with pytest.raises(ValueError, match="Unknown type 'sms'"):
            await service.count_by_type(async_session, "sms")


# ============================================================================
# Test get_all_by_type
# ============================================================================


class TestGetAllByType:
    """Test get_all_by_type method."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_all_by_type_basic(self, async_session, user_context):
        """Test get_all_by_type returns all matching entities."""
        service = ActivityService()

        # Create mixed activities
        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("email", {"title": "Email 1", "email_address": "user1@example.com"}),
            ("voice", {"title": "Call 2", "phone_number": "+2222222222"}),
            ("voice", {"title": "Call 3", "phone_number": "+3333333333"}),
        ]
        await service.bulk_create_typed(async_session, items)

        # Get all voice activities
        voice_activities = await service.get_all_by_type(async_session, "voice")

        assert len(voice_activities) == 3
        assert all(a.type == "voice" for a in voice_activities)

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_all_by_type_excludes_deleted(self, async_session, user_context):
        """Test get_all_by_type excludes soft-deleted records."""
        service = ActivityService()

        # Create and delete one activity
        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("voice", {"title": "Call 2", "phone_number": "+2222222222"}),
        ]
        activities = await service.bulk_create_typed(async_session, items)

        # Soft delete first activity
        await service.delete(async_session, activities[0].id, soft=True)

        # Get all should exclude deleted
        voice_activities = await service.get_all_by_type(
            async_session, "voice", exclude_deleted=True
        )

        assert len(voice_activities) == 1
        assert voice_activities[0].id == activities[1].id

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_all_by_type_include_deleted(self, async_session, user_context):
        """Test get_all_by_type can include soft-deleted records."""
        service = ActivityService()

        # Create and delete one activity
        items = [
            ("voice", {"title": "Call 1", "phone_number": "+1111111111"}),
            ("voice", {"title": "Call 2", "phone_number": "+2222222222"}),
        ]
        activities = await service.bulk_create_typed(async_session, items)

        # Soft delete first activity
        await service.delete(async_session, activities[0].id, soft=True)

        # Get all with deleted
        voice_activities = await service.get_all_by_type(
            async_session, "voice", exclude_deleted=False
        )

        assert len(voice_activities) == 2

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_all_by_type_unknown_type(self, async_session):
        """Test get_all_by_type with unknown type raises ValueError."""
        service = ActivityService()

        with pytest.raises(ValueError, match="Unknown type 'sms'"):
            await service.get_all_by_type(async_session, "sms")
