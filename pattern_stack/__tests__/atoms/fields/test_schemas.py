"""Tests for field definition schemas."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.fields.schemas import (
    ExtendedColumnMetadataResponse,
    ExternalFieldMappingCreate,
    FieldDefinitionCreate,
    FieldDefinitionResponse,
    FieldDefinitionUpdate,
    FieldValueUpdate,
    SemanticImportance,
    UIMetadataSchema,
)
from pattern_stack.atoms.fields.types import (
    ConflictResolution,
    FieldType,
    FixedFieldSync,
    SourceType,
    SyncDirection,
)


class TestFieldDefinitionCreate:
    """Tests for FieldDefinitionCreate schema."""

    def test_valid_create(self) -> None:
        """Test creating a valid field definition."""
        data = FieldDefinitionCreate(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            choices=["West", "East", "Central"],
        )
        assert data.field_name == "region"
        assert data.field_type == FieldType.SELECT
        assert data.choices == ["West", "East", "Central"]
        assert data.required is False  # Default
        assert data.display_order == 0  # Default

    def test_valid_create_with_all_fields(self) -> None:
        """Test creating with all optional fields."""
        data = FieldDefinitionCreate(
            source_type=SourceType.EXTERNAL,
            source_id=uuid4(),
            entity_type="account",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            ui_metadata=UIMetadataSchema(
                label="Salesforce Score", importance=SemanticImportance.PRIMARY
            ),
            required=True,
            validation_rules={"min": 0, "max": 100},
            default_value=50,
            display_order=10,
            visibility="admin_only",
            external_field_id="Score__c",
            integration_type="salesforce",
            sync_direction=SyncDirection.INBOUND,
        )
        assert data.required is True
        assert data.external_field_id == "Score__c"
        assert data.sync_direction == SyncDirection.INBOUND
        assert data.ui_metadata is not None
        assert data.ui_metadata.label == "Salesforce Score"
        assert data.ui_metadata.importance == SemanticImportance.PRIMARY

    def test_field_name_pattern(self) -> None:
        """Test field name must be snake_case."""
        with pytest.raises(ValidationError) as exc_info:
            FieldDefinitionCreate(
                source_type=SourceType.ORG,
                source_id=uuid4(),
                entity_type="account",
                field_name="InvalidName",  # Not snake_case
                field_type=FieldType.TEXT,
            )
        assert "field_name" in str(exc_info.value)

    def test_field_name_reserved(self) -> None:
        """Test reserved field names are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            FieldDefinitionCreate(
                source_type=SourceType.ORG,
                source_id=uuid4(),
                entity_type="account",
                field_name="id",  # Reserved
                field_type=FieldType.TEXT,
            )
        assert "reserved" in str(exc_info.value).lower()

    def test_field_name_reserved_created_at(self) -> None:
        """Test created_at is reserved."""
        with pytest.raises(ValidationError) as exc_info:
            FieldDefinitionCreate(
                source_type=SourceType.ORG,
                source_id=uuid4(),
                entity_type="account",
                field_name="created_at",
                field_type=FieldType.DATETIME,
            )
        assert "reserved" in str(exc_info.value).lower()

    def test_field_name_reserved_python_keyword(self) -> None:
        """Test Python keywords are reserved."""
        python_keywords = ["class", "def", "return", "import", "from", "if", "else"]
        for keyword in python_keywords:
            with pytest.raises(ValidationError) as exc_info:
                FieldDefinitionCreate(
                    source_type=SourceType.ORG,
                    source_id=uuid4(),
                    entity_type="account",
                    field_name=keyword,
                    field_type=FieldType.TEXT,
                )
            assert "reserved" in str(exc_info.value).lower()

    def test_field_name_reserved_mixin_fields(self) -> None:
        """Test mixin field names are reserved."""
        mixin_fields = ["org_fields", "user_fields", "external_fields"]
        for field_name in mixin_fields:
            with pytest.raises(ValidationError) as exc_info:
                FieldDefinitionCreate(
                    source_type=SourceType.ORG,
                    source_id=uuid4(),
                    entity_type="account",
                    field_name=field_name,
                    field_type=FieldType.TEXT,
                )
            assert "reserved" in str(exc_info.value).lower()

    def test_field_name_reserved_sqlalchemy_internals(self) -> None:
        """Test SQLAlchemy internal names are reserved."""
        sqlalchemy_fields = ["metadata", "registry", "query"]
        for field_name in sqlalchemy_fields:
            with pytest.raises(ValidationError) as exc_info:
                FieldDefinitionCreate(
                    source_type=SourceType.ORG,
                    source_id=uuid4(),
                    entity_type="account",
                    field_name=field_name,
                    field_type=FieldType.TEXT,
                )
            assert "reserved" in str(exc_info.value).lower()

    def test_entity_type_max_length(self) -> None:
        """Test entity_type max length validation."""
        with pytest.raises(ValidationError):
            FieldDefinitionCreate(
                source_type=SourceType.ORG,
                source_id=uuid4(),
                entity_type="a" * 51,  # Too long
                field_name="test",
                field_type=FieldType.TEXT,
            )

    def test_field_name_valid_patterns(self) -> None:
        """Test various valid field name patterns."""
        valid_names = ["region", "my_field", "field123", "a1b2c3"]
        for name in valid_names:
            data = FieldDefinitionCreate(
                source_type=SourceType.ORG,
                source_id=uuid4(),
                entity_type="account",
                field_name=name,
                field_type=FieldType.TEXT,
            )
            assert data.field_name == name


class TestUIMetadataSchema:
    """Tests for UIMetadataSchema validation."""

    def test_valid_metadata(self) -> None:
        """Test valid metadata is accepted."""
        metadata = UIMetadataSchema(
            label="Sales Region",
            importance=SemanticImportance.PRIMARY,
            group="custom",
            help="Select the sales region",
        )
        assert metadata.label == "Sales Region"
        assert metadata.importance == SemanticImportance.PRIMARY
        assert metadata.group == "custom"
        assert metadata.help == "Select the sales region"

    def test_valid_metadata_with_string_importance(self) -> None:
        """Test that string importance values work."""
        metadata = UIMetadataSchema(importance="primary")  # type: ignore[arg-type]
        assert metadata.importance == SemanticImportance.PRIMARY

        metadata = UIMetadataSchema(importance="secondary")  # type: ignore[arg-type]
        assert metadata.importance == SemanticImportance.SECONDARY

        metadata = UIMetadataSchema(importance="tertiary")  # type: ignore[arg-type]
        assert metadata.importance == SemanticImportance.TERTIARY

    def test_rejects_invalid_importance(self) -> None:
        """Test that invalid importance values are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UIMetadataSchema(importance="invalid")  # type: ignore[arg-type]
        assert "importance" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            UIMetadataSchema(importance="super")  # type: ignore[arg-type]
        assert "importance" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            UIMetadataSchema(importance="urgent")  # type: ignore[arg-type]
        assert "importance" in str(exc_info.value)

    def test_accepts_backward_compatible_importance(self) -> None:
        """Test that severity-based importance values are accepted for backward compatibility."""
        # These were the old severity-based values
        metadata = UIMetadataSchema(importance="critical")  # type: ignore[arg-type]
        assert metadata.importance == SemanticImportance.CRITICAL

        metadata = UIMetadataSchema(importance="high")  # type: ignore[arg-type]
        assert metadata.importance == SemanticImportance.HIGH

        metadata = UIMetadataSchema(importance="medium")  # type: ignore[arg-type]
        assert metadata.importance == SemanticImportance.MEDIUM

        metadata = UIMetadataSchema(importance="low")  # type: ignore[arg-type]
        assert metadata.importance == SemanticImportance.LOW

        metadata = UIMetadataSchema(importance="minimal")  # type: ignore[arg-type]
        assert metadata.importance == SemanticImportance.MINIMAL

    def test_rejects_unknown_keys(self) -> None:
        """Test that unknown keys are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UIMetadataSchema(section="custom")  # type: ignore[call-arg]
        # Check for 'extra' validation error
        assert (
            "section" in str(exc_info.value) or "extra" in str(exc_info.value).lower()
        )

    def test_all_fields_optional(self) -> None:
        """Test that all fields are optional."""
        metadata = UIMetadataSchema()
        assert metadata.label is None
        assert metadata.importance is None
        assert metadata.group is None
        assert metadata.help is None
        assert metadata.placeholder is None
        assert metadata.type is None
        assert metadata.sortable is None
        assert metadata.filterable is None
        assert metadata.format is None
        assert metadata.visible is None

    def test_valid_importance_values(self) -> None:
        """Test all valid importance values."""
        for importance in [
            SemanticImportance.PRIMARY,
            SemanticImportance.SECONDARY,
            SemanticImportance.TERTIARY,
        ]:
            metadata = UIMetadataSchema(importance=importance)
            assert metadata.importance == importance

    def test_format_dict(self) -> None:
        """Test format dict is preserved."""
        format_config = {"currency": "USD", "decimals": 2}
        metadata = UIMetadataSchema(format=format_config)
        assert metadata.format == format_config

    def test_boolean_fields(self) -> None:
        """Test boolean fields work correctly."""
        metadata = UIMetadataSchema(sortable=True, filterable=False, visible=False)
        assert metadata.sortable is True
        assert metadata.filterable is False
        assert metadata.visible is False


class TestFieldDefinitionCreateWithUIMetadata:
    """Test FieldDefinitionCreate with UIMetadataSchema."""

    def test_accepts_valid_ui_metadata(self) -> None:
        """Test that valid ui_metadata is accepted."""
        data = FieldDefinitionCreate(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata=UIMetadataSchema(
                label="Region",
                importance=SemanticImportance.PRIMARY,
            ),
            choices=["West", "East"],
        )
        assert data.ui_metadata is not None
        assert data.ui_metadata.label == "Region"
        assert data.ui_metadata.importance == SemanticImportance.PRIMARY

    def test_accepts_none_ui_metadata(self) -> None:
        """Test that None ui_metadata is accepted."""
        data = FieldDefinitionCreate(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata=None,
            choices=["West", "East"],
        )
        assert data.ui_metadata is None

    def test_accepts_empty_ui_metadata(self) -> None:
        """Test that empty UIMetadataSchema is accepted."""
        data = FieldDefinitionCreate(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata=UIMetadataSchema(),  # Empty but valid
            choices=["West", "East"],
        )
        assert data.ui_metadata is not None
        assert data.ui_metadata.label is None

    def test_rejects_invalid_ui_metadata_dict(self) -> None:
        """Test that plain dicts are not accepted for ui_metadata."""
        with pytest.raises(ValidationError):
            FieldDefinitionCreate(
                source_type=SourceType.ORG,
                source_id=uuid4(),
                entity_type="account",
                field_name="region",
                field_type=FieldType.SELECT,
                ui_metadata={"section": "custom"},  # type: ignore[arg-type]
            )


class TestFieldDefinitionUpdate:
    """Tests for FieldDefinitionUpdate schema."""

    def test_empty_update(self) -> None:
        """Test empty update is valid."""
        data = FieldDefinitionUpdate()
        assert data.ui_metadata is None
        assert data.required is None

    def test_partial_update(self) -> None:
        """Test partial update."""
        data = FieldDefinitionUpdate(
            ui_metadata=UIMetadataSchema(label="New Label"),
            required=True,
        )
        assert data.ui_metadata is not None
        assert data.ui_metadata.label == "New Label"
        assert data.required is True
        assert data.choices is None  # Not provided

    def test_update_all_fields(self) -> None:
        """Test updating all fields."""
        data = FieldDefinitionUpdate(
            ui_metadata=UIMetadataSchema(label="Updated"),
            required=True,
            choices=["A", "B"],
            validation_rules={"min": 0},
            default_value="A",
            display_order=5,
            visibility="owner_only",
            is_active=False,
        )
        assert data.is_active is False
        assert data.visibility == "owner_only"
        assert data.ui_metadata is not None
        assert data.ui_metadata.label == "Updated"


class TestFieldDefinitionResponse:
    """Tests for FieldDefinitionResponse schema."""

    def test_from_attributes(self) -> None:
        """Test creating response from object attributes."""

        # Simulate a model object using a simple namespace
        class MockFieldDef:
            def __init__(self) -> None:
                self.id = uuid4()
                self.reference_number = "FLD-2024-000001"
                self.source_type = "org"
                self.source_id = uuid4()
                self.entity_type = "account"
                self.field_name = "region"
                self.field_type = "select"
                self.ui_metadata = {"label": "Region"}
                self.required = False
                self.choices = ["West", "East"]
                self.validation_rules = None
                self.default_value = None
                self.display_order = 0
                self.visibility = "public"
                self.is_active = True
                self.external_field_id = None
                self.integration_type = None
                self.sync_direction = None

        response = FieldDefinitionResponse.model_validate(MockFieldDef())
        assert response.field_name == "region"
        assert response.choices == ["West", "East"]


class TestFieldValueUpdate:
    """Tests for FieldValueUpdate schema."""

    def test_org_fields_only(self) -> None:
        """Test updating only org fields."""
        data = FieldValueUpdate(org_fields={"region": "West", "segment": "Enterprise"})
        assert data.org_fields == {"region": "West", "segment": "Enterprise"}
        assert data.user_fields is None

    def test_user_fields_only(self) -> None:
        """Test updating only user fields."""
        data = FieldValueUpdate(user_fields={"my_notes": "Follow up needed"})
        assert data.user_fields == {"my_notes": "Follow up needed"}
        assert data.org_fields is None

    def test_both_fields(self) -> None:
        """Test updating both org and user fields."""
        data = FieldValueUpdate(
            org_fields={"region": "West"},
            user_fields={"my_notes": "Important"},
        )
        assert data.org_fields == {"region": "West"}
        assert data.user_fields == {"my_notes": "Important"}


class TestExtendedColumnMetadataResponse:
    """Tests for ExtendedColumnMetadataResponse schema."""

    def test_minimal_response(self) -> None:
        """Test minimal response."""
        data = ExtendedColumnMetadataResponse(
            columns=[],
            entity="account",
            view="list",
        )
        assert data.columns == []
        assert data.entity == "account"
        assert data.view == "list"
        assert data.version == "1.0"  # Default
        assert data.by_source == {}  # Default

    def test_full_response(self) -> None:
        """Test full response with all fields."""
        system_fields = [
            {"field": "id", "label": "ID", "type": "uuid"},
            {"field": "name", "label": "Name", "type": "text"},
        ]
        org_fields = [
            {"field": "region", "label": "Region", "type": "select"},
        ]

        data = ExtendedColumnMetadataResponse(
            columns=system_fields + org_fields,
            entity="account",
            view="list",
            by_source={
                "system": system_fields,
                "org": org_fields,
                "user": [],
                "external": {},
            },
        )
        assert len(data.columns) == 3
        assert len(data.by_source["system"]) == 2
        assert len(data.by_source["org"]) == 1


class TestExternalFieldMappingCreate:
    """Tests for ExternalFieldMappingCreate schema."""

    def test_valid_create(self) -> None:
        """Test creating a valid external field mapping."""
        data = ExternalFieldMappingCreate(
            integration_id=uuid4(),
            integration_type="salesforce",
            entity_type="account",
            external_field="Name",
        )
        assert data.external_field == "Name"
        assert data.also_maps_to_fixed is None
        assert data.fixed_field_sync == FixedFieldSync.ON_CREATE  # Default
        assert data.conflict_resolution == ConflictResolution.EXTERNAL_WINS  # Default

    def test_create_with_fixed_mapping(self) -> None:
        """Test creating mapping that also updates fixed field."""
        data = ExternalFieldMappingCreate(
            integration_id=uuid4(),
            integration_type="salesforce",
            entity_type="account",
            external_field="Name",
            also_maps_to_fixed="name",
            fixed_field_sync=FixedFieldSync.ALWAYS,
            conflict_resolution=ConflictResolution.LOCAL_WINS,
        )
        assert data.also_maps_to_fixed == "name"
        assert data.fixed_field_sync == FixedFieldSync.ALWAYS
        assert data.conflict_resolution == ConflictResolution.LOCAL_WINS

    def test_create_with_transform(self) -> None:
        """Test creating mapping with transform config."""
        data = ExternalFieldMappingCreate(
            integration_id=uuid4(),
            integration_type="salesforce",
            entity_type="account",
            external_field="Industry",
            transform_config={
                "type": "map",
                "mapping": {
                    "Technology": "Tech",
                    "Financial Services": "Finance",
                },
            },
        )
        assert data.transform_config is not None
        assert data.transform_config["type"] == "map"
