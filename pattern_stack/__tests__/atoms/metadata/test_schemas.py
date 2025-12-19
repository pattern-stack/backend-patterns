"""Tests for metadata schemas."""

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.metadata import (
    ColumnMetadata,
    ColumnMetadataResponse,
    EntityReference,
    FieldGroupMetadata,
    UIImportance,
    UIType,
)


class TestUIType:
    """Test UIType enum."""

    def test_uitype_values_exist(self) -> None:
        """Test all expected UIType values exist."""
        assert UIType.TEXT.value == "text"
        assert UIType.NUMBER.value == "number"
        assert UIType.BOOLEAN.value == "boolean"
        assert UIType.DATE.value == "date"
        assert UIType.DATETIME.value == "datetime"
        assert UIType.EMAIL.value == "email"
        assert UIType.MONEY.value == "money"  # Canonical name
        assert UIType.PERCENT.value == "percent"
        assert UIType.BADGE.value == "badge"
        assert UIType.STATUS.value == "status"
        assert UIType.ENTITY.value == "entity"
        assert UIType.USER.value == "user"

    def test_uitype_string_serialization(self) -> None:
        """Test UIType serializes as string."""
        assert UIType.TEXT.value == "text"
        assert UIType.EMAIL.value == "email"

    def test_uitype_in_json(self) -> None:
        """Test UIType works in JSON context."""
        import json

        data = {"type": UIType.EMAIL}
        json_str = json.dumps(data, default=str)
        assert "email" in json_str


class TestUIImportance:
    """Test UIImportance enum."""

    def test_uiimportance_values_exist(self) -> None:
        """Test all expected UIImportance values exist."""
        assert UIImportance.CRITICAL.value == "critical"
        assert UIImportance.HIGH.value == "high"
        assert UIImportance.MEDIUM.value == "medium"
        assert UIImportance.LOW.value == "low"
        assert UIImportance.MINIMAL.value == "minimal"

    def test_uiimportance_string_serialization(self) -> None:
        """Test UIImportance serializes as string."""
        assert UIImportance.CRITICAL.value == "critical"
        assert UIImportance.HIGH.value == "high"


class TestColumnMetadata:
    """Test ColumnMetadata schema."""

    def test_column_metadata_creation_minimal(self) -> None:
        """Test creating ColumnMetadata with minimal required fields."""
        metadata = ColumnMetadata(
            field="email",
            label="Email Address",
            type=UIType.EMAIL,
            importance=UIImportance.CRITICAL,
        )

        assert metadata.field == "email"
        assert metadata.label == "Email Address"
        assert metadata.type == UIType.EMAIL
        assert metadata.importance == UIImportance.CRITICAL
        # Check defaults
        assert metadata.group is None
        assert metadata.sortable is True
        assert metadata.filterable is True
        assert metadata.format is None
        assert metadata.description is None
        assert metadata.placeholder is None
        assert metadata.visible is True
        assert metadata.required is False
        assert metadata.computed is False

    def test_column_metadata_creation_full(self) -> None:
        """Test creating ColumnMetadata with all fields."""
        metadata = ColumnMetadata(
            field="deal_value",
            label="Deal Value",
            type=UIType.MONEY,  # Canonical name
            importance=UIImportance.HIGH,
            group="Financial",
            sortable=True,
            filterable=True,
            format={"currency": "USD", "decimals": 2},
            description="Total value of the deal",
            placeholder="0.00",
            visible=True,
            required=True,
            computed=False,
        )

        assert metadata.field == "deal_value"
        assert metadata.group == "Financial"
        assert metadata.format == {"currency": "USD", "decimals": 2}
        assert metadata.description == "Total value of the deal"
        assert metadata.required is True

    def test_column_metadata_validation_missing_required(self) -> None:
        """Test ColumnMetadata raises ValidationError for missing required fields."""
        with pytest.raises(ValidationError) as exc_info:
            ColumnMetadata(field="email")  # type: ignore

        errors = exc_info.value.errors()
        error_fields = {e["loc"][0] for e in errors}
        assert "label" in error_fields
        assert "type" in error_fields
        assert "importance" in error_fields

    def test_column_metadata_json_serialization(self) -> None:
        """Test ColumnMetadata serializes to JSON correctly."""
        metadata = ColumnMetadata(
            field="email",
            label="Email",
            type=UIType.EMAIL,
            importance=UIImportance.CRITICAL,
        )

        json_data = metadata.model_dump()
        assert json_data["field"] == "email"
        assert json_data["type"] == "email"  # Enum serialized as string
        assert json_data["importance"] == "critical"

    def test_column_metadata_model_dump_mode_json(self) -> None:
        """Test ColumnMetadata dumps in JSON mode correctly."""
        metadata = ColumnMetadata(
            field="status",
            label="Status",
            type=UIType.STATUS,  # Canonical name
            importance=UIImportance.HIGH,
        )

        json_data = metadata.model_dump(mode="json")
        assert isinstance(json_data["type"], str)
        assert json_data["type"] == "status"


class TestColumnMetadataResponse:
    """Test ColumnMetadataResponse schema."""

    def test_column_metadata_response_creation(self) -> None:
        """Test creating ColumnMetadataResponse."""
        columns = [
            ColumnMetadata(
                field="id",
                label="ID",
                type=UIType.TEXT,
                importance=UIImportance.MINIMAL,
            ),
            ColumnMetadata(
                field="name",
                label="Name",
                type=UIType.TEXT,
                importance=UIImportance.CRITICAL,
            ),
        ]

        response = ColumnMetadataResponse(
            columns=columns, entity="account", view="list", version="1.0"
        )

        assert len(response.columns) == 2
        assert response.entity == "account"
        assert response.view == "list"
        assert response.version == "1.0"

    def test_column_metadata_response_default_version(self) -> None:
        """Test ColumnMetadataResponse uses default version."""
        response = ColumnMetadataResponse(columns=[], entity="account", view="list")

        assert response.version == "1.0"

    def test_column_metadata_response_validation_missing_required(self) -> None:
        """Test ColumnMetadataResponse raises ValidationError for missing fields."""
        with pytest.raises(ValidationError) as exc_info:
            ColumnMetadataResponse(columns=[])  # type: ignore

        errors = exc_info.value.errors()
        error_fields = {e["loc"][0] for e in errors}
        assert "entity" in error_fields
        assert "view" in error_fields

    def test_column_metadata_response_json_serialization(self) -> None:
        """Test ColumnMetadataResponse serializes correctly."""
        columns = [
            ColumnMetadata(
                field="email",
                label="Email",
                type=UIType.EMAIL,
                importance=UIImportance.CRITICAL,
            )
        ]

        response = ColumnMetadataResponse(columns=columns, entity="user", view="form")

        json_data = response.model_dump()
        assert json_data["entity"] == "user"
        assert json_data["view"] == "form"
        assert len(json_data["columns"]) == 1
        assert json_data["columns"][0]["field"] == "email"


class TestFieldGroupMetadata:
    """Test FieldGroupMetadata schema."""

    def test_field_group_metadata_creation_minimal(self) -> None:
        """Test creating FieldGroupMetadata with minimal fields."""
        group = FieldGroupMetadata(name="contact_info", label="Contact Information")

        assert group.name == "contact_info"
        assert group.label == "Contact Information"
        # Check defaults
        assert group.description is None
        assert group.order == 0
        assert group.collapsible is True
        assert group.collapsed_default is False

    def test_field_group_metadata_creation_full(self) -> None:
        """Test creating FieldGroupMetadata with all fields."""
        group = FieldGroupMetadata(
            name="advanced",
            label="Advanced Settings",
            description="Advanced configuration options",
            order=10,
            collapsible=True,
            collapsed_default=True,
        )

        assert group.name == "advanced"
        assert group.description == "Advanced configuration options"
        assert group.order == 10
        assert group.collapsed_default is True

    def test_field_group_metadata_validation_missing_required(self) -> None:
        """Test FieldGroupMetadata raises ValidationError for missing fields."""
        with pytest.raises(ValidationError) as exc_info:
            FieldGroupMetadata(name="test")  # type: ignore

        errors = exc_info.value.errors()
        error_fields = {e["loc"][0] for e in errors}
        assert "label" in error_fields

    def test_field_group_metadata_json_serialization(self) -> None:
        """Test FieldGroupMetadata serializes correctly."""
        group = FieldGroupMetadata(name="timestamps", label="Timestamps", order=99)

        json_data = group.model_dump()
        assert json_data["name"] == "timestamps"
        assert json_data["label"] == "Timestamps"
        assert json_data["order"] == 99


class TestEntityReference:
    """Test EntityReference schema."""

    def test_entity_reference_creation_minimal(self) -> None:
        """Test creating EntityReference with minimal required fields."""
        ref = EntityReference(entity="categories")

        assert ref.entity == "categories"
        assert ref.display_field == "name"  # Default
        assert ref.endpoint is None

    def test_entity_reference_creation_full(self) -> None:
        """Test creating EntityReference with all fields."""
        ref = EntityReference(
            entity="accounts",
            display_field="title",
            endpoint="/api/v1/accounts",
        )

        assert ref.entity == "accounts"
        assert ref.display_field == "title"
        assert ref.endpoint == "/api/v1/accounts"

    def test_entity_reference_validation_missing_required(self) -> None:
        """Test EntityReference raises ValidationError for missing entity."""
        with pytest.raises(ValidationError) as exc_info:
            EntityReference()  # type: ignore

        errors = exc_info.value.errors()
        error_fields = {e["loc"][0] for e in errors}
        assert "entity" in error_fields

    def test_entity_reference_json_serialization(self) -> None:
        """Test EntityReference serializes to JSON correctly."""
        ref = EntityReference(entity="users", display_field="email")

        json_data = ref.model_dump()
        assert json_data["entity"] == "users"
        assert json_data["display_field"] == "email"
        assert json_data["endpoint"] is None


class TestColumnMetadataWithReference:
    """Test ColumnMetadata with reference field for entity types."""

    def test_column_metadata_with_reference(self) -> None:
        """Test creating ColumnMetadata with entity reference."""
        ref = EntityReference(entity="categories", display_field="name")
        metadata = ColumnMetadata(
            field="category_id",
            label="Category",
            type=UIType.ENTITY,
            importance=UIImportance.HIGH,
            reference=ref,
        )

        assert metadata.reference is not None
        assert metadata.reference.entity == "categories"
        assert metadata.reference.display_field == "name"

    def test_column_metadata_without_reference(self) -> None:
        """Test ColumnMetadata defaults to no reference."""
        metadata = ColumnMetadata(
            field="amount",
            label="Amount",
            type=UIType.MONEY,
            importance=UIImportance.HIGH,
        )

        assert metadata.reference is None

    def test_column_metadata_user_type_with_reference(self) -> None:
        """Test ColumnMetadata with user type and reference."""
        ref = EntityReference(entity="users", display_field="email")
        metadata = ColumnMetadata(
            field="created_by",
            label="Created By",
            type=UIType.USER,
            importance=UIImportance.LOW,
            reference=ref,
        )

        assert metadata.type == UIType.USER
        assert metadata.reference is not None
        assert metadata.reference.entity == "users"

    def test_column_metadata_reference_json_serialization(self) -> None:
        """Test ColumnMetadata with reference serializes correctly."""
        ref = EntityReference(entity="accounts", display_field="title")
        metadata = ColumnMetadata(
            field="account_id",
            label="Account",
            type=UIType.ENTITY,
            importance=UIImportance.CRITICAL,
            reference=ref,
        )

        json_data = metadata.model_dump()
        assert json_data["reference"] is not None
        assert json_data["reference"]["entity"] == "accounts"
        assert json_data["reference"]["display_field"] == "title"


class TestOpenAPIGeneration:
    """Test OpenAPI schema generation."""

    def test_column_metadata_openapi_schema(self) -> None:
        """Test ColumnMetadata generates valid OpenAPI schema."""
        schema = ColumnMetadata.model_json_schema()

        assert schema["type"] == "object"
        assert "properties" in schema
        assert "field" in schema["properties"]
        assert "label" in schema["properties"]
        assert "type" in schema["properties"]
        assert "importance" in schema["properties"]

        # Check required fields
        assert "required" in schema
        assert "field" in schema["required"]
        assert "label" in schema["required"]

    def test_uitype_enum_in_openapi(self) -> None:
        """Test UIType enum appears correctly in OpenAPI schema."""
        schema = ColumnMetadata.model_json_schema()
        type_schema = schema["$defs"]["UIType"]

        assert "enum" in type_schema
        assert "text" in type_schema["enum"]
        assert "email" in type_schema["enum"]
        assert "money" in type_schema["enum"]  # Canonical name
        assert "percent" in type_schema["enum"]
        assert "badge" in type_schema["enum"]
        assert "status" in type_schema["enum"]
