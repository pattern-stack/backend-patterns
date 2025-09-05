"""Tests for typed JSON fields with Pydantic schemas in patterns.

This test module validates the BE-61 implementation for replacing untyped
JSON dictionary fields with typed Pydantic models in Pattern Stack patterns.
"""

import uuid
from typing import ClassVar

import pytest
from pydantic import Field, HttpUrl, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.actor import ActorPattern
from pattern_stack.atoms.patterns.schemas.base import TypedJSONSchema
from pattern_stack.atoms.patterns.schemas.profiles import (
    PROFILE_TYPES,
    BasicProfile,
    ContactProfile,
    OrganizationProfile,
    UserProfile,
)


# Test Models
class TestActorWithTypedProfile(ActorPattern):
    """Test actor using built-in profile type."""

    __tablename__ = "test_actors_typed"

    class Pattern:
        entity = "test_actor"
        reference_prefix = "TA"
        profile_type = "organization"  # Use built-in OrganizationProfile


class CustomMetadata(TypedJSONSchema):
    """Custom metadata schema for testing."""

    api_key: str = Field(..., min_length=10)
    webhook_url: HttpUrl | None = None
    rate_limit: int = Field(default=1000, ge=0, le=10000)
    features: list[str] = Field(default_factory=list)


class TestActorWithCustomSchema(ActorPattern):
    """Test actor using custom schemas."""

    __tablename__ = "test_actors_custom"

    class Pattern:
        entity = "test_actor_custom"
        reference_prefix = "TAC"
        profile_schema = ContactProfile  # Custom profile schema
        json_schemas: ClassVar = {"integration_metadata": CustomMetadata}


@pytest.mark.unit
class TestTypedProfileAccess:
    """Test typed profile access and validation."""

    def test_profile_type_creates_typed_field(self):
        """Profile should be accessible as typed Pydantic model."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )

        # Profile should be OrganizationProfile instance
        assert isinstance(actor.profile, OrganizationProfile)

        # Should have default values
        assert actor.profile.timezone == "UTC"
        assert actor.profile.currency == "USD"
        assert actor.profile.size is None

    def test_direct_attribute_access(self):
        """Should access profile attributes directly, not as dict."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )

        # Direct attribute access should work
        actor.profile.currency = "EUR"
        actor.profile.size = "medium"
        actor.profile.website = "https://example.com"

        assert actor.profile.currency == "EUR"
        assert actor.profile.size == "medium"
        assert str(actor.profile.website) == "https://example.com/"

        # Dict access should NOT work
        with pytest.raises(TypeError):
            _ = actor.profile["currency"]

        with pytest.raises(TypeError):
            actor.profile["currency"] = "GBP"

    def test_immediate_validation_on_assignment(self):
        """Should validate immediately when setting invalid values."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )

        # Invalid currency (not 3 chars)
        with pytest.raises(ValidationError, match="String should match pattern"):
            actor.profile.currency = "US"

        # Invalid size
        with pytest.raises(ValidationError, match="Input should be 'small'"):
            actor.profile.size = "huge"

        # Invalid fiscal year start
        with pytest.raises(
            ValidationError, match="Input should be less than or equal to 12"
        ):
            actor.profile.fiscal_year_start = 13

        # Invalid website URL
        with pytest.raises(ValidationError, match="Input should be a valid URL"):
            actor.profile.website = "not-a-url"

    def test_profile_initialization_with_data(self):
        """Should initialize profile with provided data."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
            profile=OrganizationProfile(
                industry="Technology",
                size="large",
                website="https://example.com",
                currency="EUR",
                fiscal_year_start=4,
            ),
        )

        assert actor.profile.industry == "Technology"
        assert actor.profile.size == "large"
        assert actor.profile.currency == "EUR"
        assert actor.profile.fiscal_year_start == 4

    def test_profile_initialization_from_dict(self):
        """Should auto-convert dict to profile schema on init."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
            profile={"industry": "Finance", "size": "enterprise", "currency": "GBP"},
        )

        assert isinstance(actor.profile, OrganizationProfile)
        assert actor.profile.industry == "Finance"
        assert actor.profile.size == "enterprise"
        assert actor.profile.currency == "GBP"

    def test_invalid_dict_initialization_fails(self):
        """Should fail immediately if dict has invalid data."""
        with pytest.raises(ValidationError, match="Input should be 'small'"):
            TestActorWithTypedProfile(
                reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
                display_name="Test Org",
                actor_type="organization",
                profile={"size": "invalid_size"},
            )


@pytest.mark.unit
class TestCustomSchemas:
    """Test custom schema definitions."""

    def test_custom_profile_schema(self):
        """Should use custom profile schema when specified."""
        actor = TestActorWithCustomSchema(
            reference_number=f"TAC-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Contact",
            actor_type="user",
            profile=ContactProfile(
                email="test@example.com", phone="+1234567890", preferred_contact="email"
            ),
        )

        assert isinstance(actor.profile, ContactProfile)
        assert actor.profile.email == "test@example.com"
        assert actor.profile.preferred_contact == "email"

    def test_multiple_json_schemas(self):
        """Should handle multiple JSON fields with different schemas."""
        actor = TestActorWithCustomSchema(
            reference_number=f"TAC-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Contact",
            actor_type="user",
            integration_metadata=CustomMetadata(
                api_key="abc123def456",
                webhook_url="https://webhook.example.com",
                rate_limit=500,
                features=["feature1", "feature2"],
            ),
        )

        assert isinstance(actor.integration_meta, CustomMetadata)
        assert actor.integration_meta.api_key == "abc123def456"
        assert actor.integration_meta.rate_limit == 500
        assert "feature1" in actor.integration_meta.features

    def test_custom_schema_validation(self):
        """Should validate custom schemas immediately."""
        actor = TestActorWithCustomSchema(
            reference_number=f"TAC-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Contact",
            actor_type="user",
            integration_metadata=CustomMetadata(
                api_key="1234567890"  # Valid initial key
            ),
        )

        # API key too short
        with pytest.raises(
            ValidationError, match="String should have at least 10 characters"
        ):
            actor.integration_meta.api_key = "short"

        # Rate limit out of range
        with pytest.raises(
            ValidationError, match="Input should be less than or equal to 10000"
        ):
            actor.integration_meta.rate_limit = 20000

        # Invalid webhook URL
        with pytest.raises(ValidationError, match="Input should be a valid URL"):
            actor.integration_meta.webhook_url = "not-a-url"


@pytest.mark.unit
class TestBuiltInProfiles:
    """Test all built-in profile types."""

    def test_basic_profile(self):
        """Test BasicProfile schema."""
        profile = BasicProfile()
        assert profile.notes is None
        assert profile.tags == []
        assert profile.custom_fields == {}

        profile.notes = "Test notes"
        profile.tags = ["tag1", "tag2"]
        profile.custom_fields = {"key": "value"}

        assert profile.notes == "Test notes"
        assert len(profile.tags) == 2
        assert profile.custom_fields["key"] == "value"

    def test_user_profile(self):
        """Test UserProfile schema."""
        profile = UserProfile()
        assert profile.timezone == "UTC"
        assert profile.locale == "en-US"
        assert profile.theme == "auto"
        assert profile.notifications_enabled is True

        profile.first_name = "John"
        profile.last_name = "Doe"
        profile.theme = "dark"

        assert profile.first_name == "John"
        assert profile.theme == "dark"

        # Invalid theme
        with pytest.raises(ValidationError, match="Input should be 'light'"):
            profile.theme = "invalid"

    def test_organization_profile(self):
        """Test OrganizationProfile schema."""
        profile = OrganizationProfile()
        assert profile.timezone == "UTC"
        assert profile.currency == "USD"

        profile.industry = "Technology"
        profile.size = "medium"
        profile.fiscal_year_start = 7

        assert profile.industry == "Technology"
        assert profile.size == "medium"
        assert profile.fiscal_year_start == 7

    def test_contact_profile(self):
        """Test ContactProfile schema."""
        profile = ContactProfile()
        assert profile.preferred_contact == "email"

        profile.email = "test@example.com"
        profile.phone = "+1 (555) 123-4567"

        assert profile.email == "test@example.com"
        assert profile.phone == "+1 (555) 123-4567"

        # Invalid email
        with pytest.raises(ValidationError, match="value is not a valid email address"):
            profile.email = "not-an-email"

        # Invalid phone format
        with pytest.raises(ValidationError, match="String should match pattern"):
            profile.phone = "invalid-phone"

    def test_profile_types_registry(self):
        """Test PROFILE_TYPES registry contains all profile types."""
        assert "basic" in PROFILE_TYPES
        assert "organization" in PROFILE_TYPES
        assert "user" in PROFILE_TYPES
        assert "contact" in PROFILE_TYPES

        assert PROFILE_TYPES["basic"] == BasicProfile
        assert PROFILE_TYPES["organization"] == OrganizationProfile
        assert PROFILE_TYPES["user"] == UserProfile
        assert PROFILE_TYPES["contact"] == ContactProfile


@pytest.mark.integration
@pytest.mark.asyncio
class TestDatabasePersistence:
    """Test that typed fields persist correctly to database."""

    async def test_save_and_load_typed_profile(self, async_session: AsyncSession):
        """Should serialize/deserialize typed profiles to/from database."""
        # Create with typed profile
        actor = TestActorWithTypedProfile(
            reference_number="TA-2025-000001",
            display_name="Test Org",
            actor_type="organization",
            profile=OrganizationProfile(
                industry="Technology",
                size="large",
                website="https://example.com",
                currency="EUR",
                fiscal_year_start=4,
            ),
        )

        async_session.add(actor)
        await async_session.commit()
        actor_id = actor.id

        # Clear session to force reload
        await async_session.close()

        # Reload from database
        stmt = select(TestActorWithTypedProfile).where(
            TestActorWithTypedProfile.id == actor_id
        )
        result = await async_session.execute(stmt)
        loaded_actor = result.scalar_one()

        # Should deserialize back to typed profile
        assert isinstance(loaded_actor.profile, OrganizationProfile)
        assert loaded_actor.profile.industry == "Technology"
        assert loaded_actor.profile.size == "large"
        assert loaded_actor.profile.currency == "EUR"
        assert loaded_actor.profile.fiscal_year_start == 4

    async def test_update_typed_field_persists(self, async_session: AsyncSession):
        """Should persist updates to typed fields."""
        # Create actor
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )
        async_session.add(actor)
        await async_session.commit()

        # Update typed field
        actor.profile.industry = "Finance"
        actor.profile.size = "enterprise"
        await async_session.commit()

        # Reload and verify
        await async_session.refresh(actor)
        assert actor.profile.industry == "Finance"
        assert actor.profile.size == "enterprise"


@pytest.mark.unit
class TestBackwardCompatibility:
    """Test migration path and breaking changes."""

    def test_dict_assignment_validates(self):
        """Dict assignment should validate and convert to schema."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )

        # Dict assignment should work but validate
        actor.profile = {"currency": "EUR", "size": "large"}
        assert actor.profile.currency == "EUR"
        assert actor.profile.size == "large"

        # Invalid dict should raise
        with pytest.raises(ValidationError):
            actor.profile = {"currency": "INVALID"}

    def test_no_dict_access(self):
        """Dict-style access should not work (breaking change)."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )

        # These should raise errors (no longer allowed)
        with pytest.raises(TypeError):
            _ = actor.profile["currency"]

        with pytest.raises(TypeError):
            actor.profile["currency"] = "EUR"

    def test_profile_field_exists(self):
        """New profile field should exist and be typed."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )

        # New field name should exist
        assert hasattr(actor, "profile")
        assert isinstance(actor.profile, OrganizationProfile)

        # profile_data still exists as the underlying storage
        assert hasattr(actor, "profile_data")
        # But it's now the raw dict storage
        assert isinstance(actor.profile_data, dict)

    def test_integration_meta_field_exists(self):
        """New integration_meta field should exist and be typed."""
        actor = TestActorWithCustomSchema(
            reference_number=f"TAC-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Contact",
            actor_type="user",
            integration_metadata=CustomMetadata(api_key="1234567890"),
        )

        # New field name should exist
        assert hasattr(actor, "integration_meta")
        assert isinstance(actor.integration_meta, CustomMetadata)

        # integration_metadata still exists as the underlying dict storage
        assert hasattr(actor, "integration_metadata")
        assert isinstance(actor.integration_metadata, dict)
        assert actor.integration_metadata["api_key"] == "1234567890"


@pytest.mark.unit
class TestErrorMessages:
    """Test that error messages are helpful for developers."""

    def test_validation_error_shows_field_path(self):
        """Validation errors should show clear field paths."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )

        try:
            actor.profile.currency = "INVALID"
        except ValidationError as e:
            error_str = str(e)
            assert "currency" in error_str.lower()
            assert "pattern" in error_str.lower() or "3" in error_str.lower()

    def test_type_error_for_dict_access(self):
        """Type errors for dict access should be clear."""
        actor = TestActorWithTypedProfile(
            reference_number=f"TA-2025-{uuid.uuid4().hex[:6]}",
            display_name="Test Org",
            actor_type="organization",
        )

        try:
            _ = actor.profile["currency"]
        except TypeError as e:
            error_str = str(e)
            assert (
                "subscriptable" in error_str.lower() or "getitem" in error_str.lower()
            )
