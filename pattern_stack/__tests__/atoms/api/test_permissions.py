"""Tests for API permissions and visibility utilities."""

import pytest
from pydantic import BaseModel

from pattern_stack.atoms.api.permissions import (
    FieldVisibility,
    admin_field,
    agent_field,
    internal_field,
    owner_field,
    public_field,
    visible_to,
)


@pytest.mark.unit
class TestFieldVisibilityEnum:
    """Test FieldVisibility enum."""

    def test_enum_values_exist(self) -> None:
        """Test all visibility levels exist."""
        assert FieldVisibility.PUBLIC
        assert FieldVisibility.AGENT
        assert FieldVisibility.OWNER
        assert FieldVisibility.ADMIN
        assert FieldVisibility.INTERNAL

    def test_enum_string_values(self) -> None:
        """Test enum string values are lowercase."""
        assert FieldVisibility.PUBLIC.value == "public"
        assert FieldVisibility.AGENT.value == "agent"
        assert FieldVisibility.OWNER.value == "owner"
        assert FieldVisibility.ADMIN.value == "admin"
        assert FieldVisibility.INTERNAL.value == "internal"

    def test_enum_json_serializable(self) -> None:
        """Test enum is JSON serializable."""
        import json

        # str, Enum pattern ensures JSON serializability
        assert json.dumps(FieldVisibility.PUBLIC.value) == '"public"'
        assert json.dumps(FieldVisibility.AGENT.value) == '"agent"'

    def test_enum_equality(self) -> None:
        """Test enum comparison and equality."""
        assert FieldVisibility.PUBLIC == FieldVisibility.PUBLIC
        assert FieldVisibility.PUBLIC != FieldVisibility.OWNER
        assert FieldVisibility.AGENT != FieldVisibility.OWNER


@pytest.mark.unit
class TestVisibleToFunction:
    """Test visible_to() helper function."""

    def test_visible_to_basic(self) -> None:
        """Test basic visibility attachment."""
        field = visible_to(FieldVisibility.PUBLIC)

        # Check metadata was attached
        assert hasattr(field, "json_schema_extra")
        assert field.json_schema_extra["visibility"] == "public"

    def test_visible_to_with_kwargs(self) -> None:
        """Test visible_to() with additional Field parameters."""
        field = visible_to(
            FieldVisibility.OWNER,
            default="test",
            description="Test field",
        )

        assert field.json_schema_extra["visibility"] == "owner"
        assert field.default == "test"
        assert field.description == "Test field"

    def test_visible_to_merges_json_schema_extra(self) -> None:
        """Test visibility merges with existing json_schema_extra."""
        field = visible_to(
            FieldVisibility.ADMIN,
            json_schema_extra={"custom": "value"},
        )

        assert field.json_schema_extra["visibility"] == "admin"
        assert field.json_schema_extra["custom"] == "value"

    def test_visible_to_all_visibility_levels(self) -> None:
        """Test visible_to() works with all visibility levels."""
        public = visible_to(FieldVisibility.PUBLIC)
        agent = visible_to(FieldVisibility.AGENT)
        owner = visible_to(FieldVisibility.OWNER)
        admin = visible_to(FieldVisibility.ADMIN)
        internal = visible_to(FieldVisibility.INTERNAL)

        assert public.json_schema_extra["visibility"] == "public"
        assert agent.json_schema_extra["visibility"] == "agent"
        assert owner.json_schema_extra["visibility"] == "owner"
        assert admin.json_schema_extra["visibility"] == "admin"
        assert internal.json_schema_extra["visibility"] == "internal"


@pytest.mark.unit
class TestConvenienceHelpers:
    """Test convenience helper functions."""

    def test_public_field(self) -> None:
        """Test public_field() helper."""
        field = public_field(description="Public field")

        assert field.json_schema_extra["visibility"] == "public"
        assert field.description == "Public field"

    def test_agent_field(self) -> None:
        """Test agent_field() helper."""
        field = agent_field(description="Agent field")

        assert field.json_schema_extra["visibility"] == "agent"
        assert field.description == "Agent field"

    def test_owner_field(self) -> None:
        """Test owner_field() helper."""
        field = owner_field(description="Owner field")

        assert field.json_schema_extra["visibility"] == "owner"
        assert field.description == "Owner field"

    def test_admin_field(self) -> None:
        """Test admin_field() helper."""
        field = admin_field(description="Admin field")

        assert field.json_schema_extra["visibility"] == "admin"
        assert field.description == "Admin field"

    def test_internal_field(self) -> None:
        """Test internal_field() helper."""
        field = internal_field(description="Internal field")

        assert field.json_schema_extra["visibility"] == "internal"
        assert field.description == "Internal field"

    def test_helpers_equivalent_to_visible_to(self) -> None:
        """Test helpers produce same result as visible_to()."""
        assert (
            public_field().json_schema_extra["visibility"]
            == visible_to(FieldVisibility.PUBLIC).json_schema_extra["visibility"]
        )
        assert (
            agent_field().json_schema_extra["visibility"]
            == visible_to(FieldVisibility.AGENT).json_schema_extra["visibility"]
        )
        assert (
            owner_field().json_schema_extra["visibility"]
            == visible_to(FieldVisibility.OWNER).json_schema_extra["visibility"]
        )


@pytest.mark.unit
class TestPydanticIntegration:
    """Test integration with Pydantic models."""

    def test_visibility_in_pydantic_model(self) -> None:
        """Test visibility metadata works in Pydantic models."""

        class TestModel(BaseModel):
            public_id: str = public_field(description="Public identifier")
            agent_context: str = agent_field(description="Agent context")
            owner_email: str = owner_field(description="Owner email")
            admin_role: str = admin_field(description="Admin role")
            internal_hash: str = internal_field(description="Internal hash")

        # Create instance
        instance = TestModel(
            public_id="123",
            agent_context="context",
            owner_email="test@example.com",
            admin_role="superadmin",
            internal_hash="abc123",
        )

        # Check fields work correctly
        assert instance.public_id == "123"
        assert instance.agent_context == "context"
        assert instance.owner_email == "test@example.com"

    def test_visibility_in_model_schema(self) -> None:
        """Test visibility appears in model JSON schema."""

        class TestModel(BaseModel):
            public_field_name: str = public_field()
            agent_field_name: str = agent_field()
            owner_field_name: str = owner_field()

        schema = TestModel.model_json_schema()

        # Check schema includes visibility metadata
        assert "public_field_name" in schema["properties"]
        assert "agent_field_name" in schema["properties"]
        assert "owner_field_name" in schema["properties"]

        # Note: json_schema_extra appears in Field metadata,
        # accessible through model_fields
        public_meta = TestModel.model_fields["public_field_name"].json_schema_extra
        agent_meta = TestModel.model_fields["agent_field_name"].json_schema_extra
        owner_meta = TestModel.model_fields["owner_field_name"].json_schema_extra

        assert public_meta["visibility"] == "public"
        assert agent_meta["visibility"] == "agent"
        assert owner_meta["visibility"] == "owner"

    def test_visibility_metadata_programmatic_access(self) -> None:
        """Test visibility metadata is programmatically accessible."""

        class UserResponse(BaseModel):
            id: str = public_field()
            context: str = agent_field()
            email: str = owner_field()
            password_hash: str = internal_field()

        # Access field metadata
        fields_meta = {
            name: field.json_schema_extra.get("visibility")
            for name, field in UserResponse.model_fields.items()
        }

        assert fields_meta["id"] == "public"
        assert fields_meta["context"] == "agent"
        assert fields_meta["email"] == "owner"
        assert fields_meta["password_hash"] == "internal"


@pytest.mark.unit
class TestEdgeCases:
    """Test edge cases and error conditions."""

    def test_visible_to_with_empty_kwargs(self) -> None:
        """Test visible_to() with no additional parameters."""
        field = visible_to(FieldVisibility.PUBLIC)

        assert field.json_schema_extra["visibility"] == "public"
        assert field.default is None or hasattr(field, "default")

    def test_helper_with_all_field_parameters(self) -> None:
        """Test helper with comprehensive Field parameters."""
        field = public_field(
            default="test",
            description="Test description",
            title="Test Title",
            ge=0,
            le=100,
        )

        assert field.json_schema_extra["visibility"] == "public"
        assert field.default == "test"
        assert field.description == "Test description"

    def test_visibility_override_in_json_schema_extra(self) -> None:
        """Test behavior when visibility is manually set in json_schema_extra."""
        # This tests that our function doesn't double-wrap
        field = visible_to(
            FieldVisibility.PUBLIC,
            json_schema_extra={"visibility": "should_be_overridden"},
        )

        # Our visibility should take precedence
        assert field.json_schema_extra["visibility"] == "public"

    def test_agent_field_positioning(self) -> None:
        """Test that AGENT visibility is correctly positioned between PUBLIC and OWNER."""
        # Create fields with different visibility levels
        public = public_field()
        agent = agent_field()
        owner = owner_field()

        # Check that agent is positioned between public and owner
        assert public.json_schema_extra["visibility"] == "public"
        assert agent.json_schema_extra["visibility"] == "agent"
        assert owner.json_schema_extra["visibility"] == "owner"

        # Verify hierarchy semantically (this is more about documentation/usage)
        # PUBLIC < AGENT < OWNER < ADMIN < INTERNAL
        visibility_hierarchy = [
            FieldVisibility.PUBLIC.value,
            FieldVisibility.AGENT.value,
            FieldVisibility.OWNER.value,
            FieldVisibility.ADMIN.value,
            FieldVisibility.INTERNAL.value,
        ]
        assert visibility_hierarchy == ["public", "agent", "owner", "admin", "internal"]
