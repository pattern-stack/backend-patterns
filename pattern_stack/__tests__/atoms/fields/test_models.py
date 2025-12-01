"""Tests for field definition models.

This module tests the database models for the extensible fields system:
- FieldDefinition: Runtime field definitions
- ExternalFieldMapping: External system field mappings
"""

from datetime import datetime
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.fields.models import ExternalFieldMapping, FieldDefinition
from pattern_stack.atoms.fields.types import (
    ConflictResolution,
    FieldType,
    FixedFieldSync,
    SourceType,
    SyncDirection,
)
from pattern_stack.atoms.metadata.schemas import UIImportance, UIType


class TestFieldDefinition:
    """Tests for FieldDefinition model."""

    async def test_create_minimal_field_definition(
        self, async_session: AsyncSession
    ) -> None:
        """Test creating a minimal field definition."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.TEXT,
        )
        async_session.add(field_def)
        await async_session.commit()

        assert field_def.id is not None
        assert field_def.field_name == "region"
        assert field_def.field_type == FieldType.TEXT
        assert field_def.is_active is True
        assert field_def.required is False
        assert field_def.display_order == 0

    async def test_create_with_all_fields(self, async_session: AsyncSession) -> None:
        """Test creating field definition with all fields."""
        org_id = uuid4()
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="account",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            ui_metadata={"label": "Salesforce Score", "importance": "high"},
            required=True,
            choices=None,
            validation_rules={"min": 0, "max": 100},
            default_value={"value": 50},
            display_order=10,
            is_active=True,
            visibility="admin_only",
            external_field_id="Score__c",
            integration_type="salesforce",
            sync_direction=SyncDirection.INBOUND,
        )
        async_session.add(field_def)
        await async_session.commit()

        assert field_def.required is True
        assert field_def.validation_rules == {"min": 0, "max": 100}
        assert field_def.default_value == {"value": 50}
        assert field_def.external_field_id == "Score__c"
        assert field_def.sync_direction == SyncDirection.INBOUND

    async def test_field_definition_with_choices(
        self, async_session: AsyncSession
    ) -> None:
        """Test field definition with SELECT choices."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            choices=["West", "East", "Central"],
        )
        async_session.add(field_def)
        await async_session.commit()

        assert field_def.choices == ["West", "East", "Central"]
        assert field_def.field_type == FieldType.SELECT

    async def test_field_definition_ui_metadata(
        self, async_session: AsyncSession
    ) -> None:
        """Test field definition with UI metadata."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="deal_value",
            field_type=FieldType.CURRENCY,
            ui_metadata={
                "label": "Deal Value",
                "importance": "high",
                "group": "Financial",
                "format": {"currency": "USD", "decimals": 2},
            },
        )
        async_session.add(field_def)
        await async_session.commit()

        ui_meta: dict[str, Any] = field_def.ui_metadata  # type: ignore[assignment]
        assert ui_meta["label"] == "Deal Value"
        assert ui_meta["importance"] == "high"
        format_data: dict[str, Any] = ui_meta["format"]
        assert format_data["currency"] == "USD"

    async def test_field_definition_unique_constraint(
        self, async_session: AsyncSession
    ) -> None:
        """Test unique constraint on (source_type, source_id, entity_type, field_name)."""
        org_id = uuid4()
        field_def1 = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="account",
            field_name="region",
            field_type=FieldType.TEXT,
        )
        async_session.add(field_def1)
        await async_session.commit()

        # Try to create duplicate
        field_def2 = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
        )
        async_session.add(field_def2)

        with pytest.raises(IntegrityError):
            await async_session.commit()

    def test_field_definition_pattern_config(self) -> None:
        """Test Pattern configuration for FieldDefinition."""
        assert hasattr(FieldDefinition, "Pattern")
        assert FieldDefinition.Pattern.entity == "field_definition"
        assert FieldDefinition.Pattern.reference_prefix == "FLD"
        assert FieldDefinition.Pattern.track_changes is True

    async def test_field_definition_timestamps(
        self, async_session: AsyncSession
    ) -> None:
        """Test that timestamps are automatically set."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="test_field",
            field_type=FieldType.TEXT,
        )
        async_session.add(field_def)
        await async_session.commit()

        assert field_def.created_at is not None
        assert field_def.updated_at is not None
        assert isinstance(field_def.created_at, datetime)

    async def test_to_column_metadata(self, async_session: AsyncSession) -> None:
        """Test to_column_metadata() method converts to ColumnMetadata-compatible dict."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="deal_value",
            field_type=FieldType.CURRENCY,
            ui_metadata={
                "label": "Deal Value",
                "importance": "high",
                "group": "Financial",
                "format": {"currency": "USD", "decimals": 2},
            },
            required=True,
            display_order=5,
        )
        async_session.add(field_def)
        await async_session.commit()

        metadata = field_def.to_column_metadata()

        # Check required ColumnMetadata fields
        assert metadata["field"] == "deal_value"
        assert metadata["label"] == "Deal Value"
        assert metadata["type"] == UIType.MONEY  # FieldType.CURRENCY → UIType.MONEY
        assert metadata["importance"] == UIImportance.HIGH
        assert metadata["required"] is True
        assert metadata["group"] == "Financial"
        assert metadata["format"] == {"currency": "USD", "decimals": 2}

    async def test_to_column_metadata_with_defaults(
        self, async_session: AsyncSession
    ) -> None:
        """Test to_column_metadata() with minimal field definition."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="simple_text",
            field_type=FieldType.TEXT,
        )
        async_session.add(field_def)
        await async_session.commit()

        metadata = field_def.to_column_metadata()

        assert metadata["field"] == "simple_text"
        assert metadata["label"] == "simple_text"  # Default to field_name
        assert metadata["type"] == UIType.TEXT
        # Default importance is "tertiary" which maps to LOW
        assert metadata["importance"] == UIImportance.LOW
        assert metadata["required"] is False
        assert metadata["visible"] is True


class TestToColumnMetadataImportanceMapping:
    """Test importance mapping in to_column_metadata()."""

    def test_semantic_primary_maps_to_high(self) -> None:
        """Test that 'primary' maps to UIImportance.HIGH."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata={"importance": "primary"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.HIGH

    def test_semantic_secondary_maps_to_medium(self) -> None:
        """Test that 'secondary' maps to UIImportance.MEDIUM."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="notes",
            field_type=FieldType.TEXTAREA,
            ui_metadata={"importance": "secondary"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.MEDIUM

    def test_semantic_tertiary_maps_to_low(self) -> None:
        """Test that 'tertiary' maps to UIImportance.LOW."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="internal",
            field_type=FieldType.TEXT,
            ui_metadata={"importance": "tertiary"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.LOW

    def test_help_maps_to_description(self) -> None:
        """Test that 'help' maps to 'description' in output."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata={"help": "Select the sales region"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["description"] == "Select the sales region"

    def test_backward_compatible_severity_values(self) -> None:
        """Test that severity values still work for backward compatibility."""
        # critical -> CRITICAL
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="critical_field",
            field_type=FieldType.TEXT,
            ui_metadata={"importance": "critical"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.CRITICAL

        # high -> HIGH
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="high_field",
            field_type=FieldType.TEXT,
            ui_metadata={"importance": "high"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.HIGH

        # medium -> MEDIUM
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="medium_field",
            field_type=FieldType.TEXT,
            ui_metadata={"importance": "medium"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.MEDIUM

        # low -> LOW
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="low_field",
            field_type=FieldType.TEXT,
            ui_metadata={"importance": "low"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.LOW

        # minimal -> MINIMAL
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="minimal_field",
            field_type=FieldType.TEXT,
            ui_metadata={"importance": "minimal"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.MINIMAL

    def test_description_backward_compatibility(self) -> None:
        """Test that 'description' is still accepted for backward compatibility."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata={"description": "Old style description"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["description"] == "Old style description"

    def test_help_takes_precedence_over_description(self) -> None:
        """Test that 'help' takes precedence when both are provided."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata={
                "help": "New help text",
                "description": "Old description",
            },
        )
        metadata = field_def.to_column_metadata()
        assert metadata["description"] == "New help text"


class TestFieldTypeChoicesValidation:
    """Tests for field_type validation."""

    def test_field_type_choices_validation(self) -> None:
        """Test that field_type is validated via enum choices."""
        # Valid field types from FieldType enum
        valid_types = [
            FieldType.TEXT,
            FieldType.NUMBER,
            FieldType.BOOLEAN,
            FieldType.SELECT,
        ]
        for field_type in valid_types:
            field_def = FieldDefinition(
                source_type=SourceType.ORG,
                source_id=uuid4(),
                entity_type="account",
                field_name=f"test_{field_type}",
                field_type=field_type,
            )
            assert field_def.field_type == field_type

    def test_validate_definition_select_without_choices(self) -> None:
        """Test validate_definition() raises error for SELECT without choices."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            choices=None,  # Missing choices
        )

        with pytest.raises(ValueError) as exc_info:
            field_def.validate_definition()

        assert "choices" in str(exc_info.value).lower()
        assert "select" in str(exc_info.value).lower()

    def test_validate_definition_multiselect_without_choices(self) -> None:
        """Test validate_definition() raises error for MULTISELECT without choices."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="tags",
            field_type=FieldType.MULTISELECT,
            choices=[],  # Empty choices
        )

        with pytest.raises(ValueError) as exc_info:
            field_def.validate_definition()

        assert "choices" in str(exc_info.value).lower()

    def test_validate_definition_select_with_choices_passes(self) -> None:
        """Test validate_definition() passes for SELECT with valid choices."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            choices=["West", "East", "Central"],
        )

        # Should not raise
        field_def.validate_definition()

    def test_validate_definition_external_without_integration_type(self) -> None:
        """Test validate_definition() raises error for external field without integration_type."""
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=uuid4(),
            entity_type="account",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type=None,  # Missing
        )

        with pytest.raises(ValueError) as exc_info:
            field_def.validate_definition()

        assert "integration_type" in str(exc_info.value).lower()
        assert "external" in str(exc_info.value).lower()

    def test_validate_definition_external_without_external_field_id(self) -> None:
        """Test validate_definition() raises error for external field without external_field_id."""
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=uuid4(),
            entity_type="account",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id=None,  # Missing
            integration_type="salesforce",
        )

        with pytest.raises(ValueError) as exc_info:
            field_def.validate_definition()

        assert "external_field_id" in str(exc_info.value).lower()
        assert "external" in str(exc_info.value).lower()

    def test_validate_definition_external_with_required_fields_passes(self) -> None:
        """Test validate_definition() passes for external field with all required fields."""
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=uuid4(),
            entity_type="account",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type="salesforce",
        )

        # Should not raise
        field_def.validate_definition()

    def test_validate_definition_non_external_without_integration_passes(self) -> None:
        """Test validate_definition() passes for non-external fields without integration metadata."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="custom_field",
            field_type=FieldType.TEXT,
            # No integration_type or external_field_id
        )

        # Should not raise
        field_def.validate_definition()


class TestExternalFieldMapping:
    """Tests for ExternalFieldMapping model."""

    async def test_create_minimal_mapping(self, async_session: AsyncSession) -> None:
        """Test creating a minimal external field mapping."""
        integration_id = uuid4()
        mapping = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="account",
            external_field="Name",
        )
        async_session.add(mapping)
        await async_session.commit()

        assert mapping.id is not None
        assert mapping.external_field == "Name"
        assert mapping.is_active is True
        assert mapping.fixed_field_sync == FixedFieldSync.ON_CREATE
        assert mapping.conflict_resolution == ConflictResolution.EXTERNAL_WINS

    async def test_create_with_fixed_field_mapping(
        self, async_session: AsyncSession
    ) -> None:
        """Test creating mapping that also updates fixed field."""
        integration_id = uuid4()
        mapping = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="account",
            external_field="Name",
            also_maps_to_fixed="name",
            fixed_field_sync=FixedFieldSync.ALWAYS,
            conflict_resolution=ConflictResolution.LOCAL_WINS,
        )
        async_session.add(mapping)
        await async_session.commit()

        assert mapping.also_maps_to_fixed == "name"
        assert mapping.fixed_field_sync == FixedFieldSync.ALWAYS
        assert mapping.conflict_resolution == ConflictResolution.LOCAL_WINS

    async def test_create_with_transform_config(
        self, async_session: AsyncSession
    ) -> None:
        """Test creating mapping with transform configuration."""
        integration_id = uuid4()
        mapping = ExternalFieldMapping(
            integration_id=integration_id,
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
        async_session.add(mapping)
        await async_session.commit()

        assert mapping.transform_config is not None
        assert mapping.transform_config["type"] == "map"
        assert mapping.transform_config["mapping"]["Technology"] == "Tech"

    async def test_mapping_unique_constraint(self, async_session: AsyncSession) -> None:
        """Test unique constraint on (integration_id, entity_type, external_field)."""
        integration_id = uuid4()
        mapping1 = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="account",
            external_field="Name",
        )
        async_session.add(mapping1)
        await async_session.commit()

        # Try to create duplicate
        mapping2 = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="account",
            external_field="Name",
            also_maps_to_fixed="different_field",
        )
        async_session.add(mapping2)

        with pytest.raises(IntegrityError):
            await async_session.commit()

    def test_mapping_pattern_config(self) -> None:
        """Test Pattern configuration for ExternalFieldMapping."""
        assert hasattr(ExternalFieldMapping, "Pattern")
        assert ExternalFieldMapping.Pattern.entity == "external_field_mapping"
        assert ExternalFieldMapping.Pattern.reference_prefix == "EFM"
        assert ExternalFieldMapping.Pattern.track_changes is True

    async def test_mapping_timestamps(self, async_session: AsyncSession) -> None:
        """Test that timestamps are automatically set."""
        mapping = ExternalFieldMapping(
            integration_id=uuid4(),
            integration_type="salesforce",
            entity_type="account",
            external_field="Name",
        )
        async_session.add(mapping)
        await async_session.commit()

        assert mapping.created_at is not None
        assert mapping.updated_at is not None
        assert isinstance(mapping.created_at, datetime)

    async def test_mapping_enum_defaults(self, async_session: AsyncSession) -> None:
        """Test that enum defaults are properly set."""
        mapping = ExternalFieldMapping(
            integration_id=uuid4(),
            integration_type="salesforce",
            entity_type="account",
            external_field="Name",
        )
        async_session.add(mapping)
        await async_session.commit()

        # Check defaults match FixedFieldSync and ConflictResolution enums
        assert mapping.fixed_field_sync == FixedFieldSync.ON_CREATE
        assert mapping.conflict_resolution == ConflictResolution.EXTERNAL_WINS
