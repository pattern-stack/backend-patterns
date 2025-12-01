"""Tests for FieldRegistry service.

This module tests the FieldRegistry service which aggregates system fields
(from model introspection) with custom field definitions (from database).
"""

from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.fields.models import FieldDefinition
from pattern_stack.atoms.fields.registry import FieldRegistry
from pattern_stack.atoms.fields.types import FieldType, SourceType
from pattern_stack.atoms.fields.validators import FieldValidationError
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field


# Test model with ExtensibleFieldsMixin for registry testing
class RegistryTestAccount(BasePattern):
    """Test model for registry testing."""

    __tablename__ = "test_registry_accounts"

    class Pattern:
        """Pattern configuration."""

        entity = "test_account"
        reference_prefix = "TACC"

    name = Field(str, required=True, max_length=100)
    email = Field(str, required=True, max_length=255)
    revenue = Field(int, nullable=True)


@pytest.mark.unit
class TestFieldRegistryGetEffectiveFields:
    """Tests for FieldRegistry.get_effective_fields()."""

    async def test_get_effective_fields_system_only(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_effective_fields returns system fields when no custom fields exist."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()
        user_id = uuid4()

        result = await registry.get_effective_fields(
            model_class=RegistryTestAccount,
            source_id=org_id,
            user_id=user_id,
            view="list",
        )

        # Verify structure
        assert "columns" in result
        assert "entity" in result
        assert "view" in result
        assert "version" in result
        assert "by_source" in result

        # Verify entity metadata
        assert result["entity"] == "test_registry_accounts"
        assert result["view"] == "list"
        assert result["version"] == "1.0"

        # Verify by_source structure
        assert "system" in result["by_source"]
        assert "org" in result["by_source"]
        assert "user" in result["by_source"]
        assert "external" in result["by_source"]

        # Verify system fields are populated
        system_fields = result["by_source"]["system"]
        assert len(system_fields) > 0

        # Verify all system fields have source annotation
        for field in system_fields:
            assert field["source"] == "system"

        # Verify system fields are in columns list
        assert len(result["columns"]) == len(system_fields)

        # Verify org/user/external are empty
        assert result["by_source"]["org"] == []
        assert result["by_source"]["user"] == []
        assert result["by_source"]["external"] == {}

    async def test_get_effective_fields_with_org_fields(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_effective_fields includes organization custom fields."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()
        user_id = uuid4()

        # Create org field definitions
        org_field1 = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="region",
            field_type=FieldType.SELECT,
            choices=["West", "East", "Central"],
            ui_metadata={"label": "Sales Region", "importance": "high"},
            display_order=10,
        )
        org_field2 = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="segment",
            field_type=FieldType.TEXT,
            ui_metadata={"label": "Customer Segment", "importance": "medium"},
            display_order=20,
        )
        async_session.add_all([org_field1, org_field2])
        await async_session.commit()

        result = await registry.get_effective_fields(
            model_class=RegistryTestAccount,
            source_id=org_id,
            user_id=user_id,
            view="list",
        )

        # Verify org fields are present
        org_fields = result["by_source"]["org"]
        assert len(org_fields) == 2

        # Verify field metadata structure
        region_field = next(f for f in org_fields if f["field"] == "region")
        assert region_field["label"] == "Sales Region"
        assert region_field["type"].value == "badge"  # SELECT maps to BADGE UIType
        assert region_field["source"] == "org"

        # Verify org fields are in columns list
        all_field_names = [f["field"] for f in result["columns"]]
        assert "region" in all_field_names
        assert "segment" in all_field_names

    async def test_get_effective_fields_with_user_fields(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_effective_fields includes user personal fields."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()
        user_id = uuid4()

        # Create user field definition
        user_field = FieldDefinition(
            source_type=SourceType.USER,
            source_id=user_id,
            entity_type="test_registry_accounts",
            field_name="my_notes",
            field_type=FieldType.TEXTAREA,
            ui_metadata={"label": "My Notes", "importance": "low"},
        )
        async_session.add(user_field)
        await async_session.commit()

        result = await registry.get_effective_fields(
            model_class=RegistryTestAccount,
            source_id=org_id,
            user_id=user_id,
            view="list",
        )

        # Verify user fields are present
        user_fields = result["by_source"]["user"]
        assert len(user_fields) == 1
        assert user_fields[0]["field"] == "my_notes"
        assert user_fields[0]["source"] == "user"

    async def test_get_effective_fields_with_external_fields(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_effective_fields includes external integration fields."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()
        user_id = uuid4()

        # Create external field definitions for different integrations
        sf_field = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type="salesforce",
            ui_metadata={"label": "Salesforce Score"},
        )
        hubspot_field = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="hs_lead_status",
            field_type=FieldType.TEXT,
            external_field_id="leadstatus",
            integration_type="hubspot",
            ui_metadata={"label": "HubSpot Lead Status"},
        )
        async_session.add_all([sf_field, hubspot_field])
        await async_session.commit()

        result = await registry.get_effective_fields(
            model_class=RegistryTestAccount,
            source_id=org_id,
            user_id=user_id,
            integration_types=["salesforce", "hubspot"],
            view="list",
        )

        # Verify external fields are grouped by integration type
        external_fields = result["by_source"]["external"]
        assert "salesforce" in external_fields
        assert "hubspot" in external_fields

        # Verify Salesforce field
        sf_fields = external_fields["salesforce"]
        assert len(sf_fields) == 1
        assert sf_fields[0]["field"] == "sf_score"
        assert sf_fields[0]["source"] == "external"

        # Verify HubSpot field
        hs_fields = external_fields["hubspot"]
        assert len(hs_fields) == 1
        assert hs_fields[0]["field"] == "hs_lead_status"

    async def test_get_effective_fields_filters_integration_types(
        self, async_session: AsyncSession
    ) -> None:
        """Test that integration_types parameter filters external fields."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create external fields for multiple integrations
        sf_field = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            integration_type="salesforce",
        )
        hubspot_field = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="hs_status",
            field_type=FieldType.TEXT,
            integration_type="hubspot",
        )
        async_session.add_all([sf_field, hubspot_field])
        await async_session.commit()

        # Request only Salesforce integration
        result = await registry.get_effective_fields(
            model_class=RegistryTestAccount,
            source_id=org_id,
            integration_types=["salesforce"],
            view="list",
        )

        external_fields = result["by_source"]["external"]
        assert "salesforce" in external_fields
        assert "hubspot" not in external_fields

    async def test_get_effective_fields_excludes_inactive_fields(
        self, async_session: AsyncSession
    ) -> None:
        """Test that inactive custom fields are excluded."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create active and inactive field definitions
        active_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="active_field",
            field_type=FieldType.TEXT,
            is_active=True,
        )
        inactive_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="inactive_field",
            field_type=FieldType.TEXT,
            is_active=False,
        )
        async_session.add_all([active_field, inactive_field])
        await async_session.commit()

        result = await registry.get_effective_fields(
            model_class=RegistryTestAccount,
            source_id=org_id,
            view="list",
        )

        # Verify only active field is included
        org_fields = result["by_source"]["org"]
        field_names = [f["field"] for f in org_fields]
        assert "active_field" in field_names
        assert "inactive_field" not in field_names

    async def test_get_effective_fields_respects_display_order(
        self, async_session: AsyncSession
    ) -> None:
        """Test that custom fields are ordered by display_order."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create fields with different display orders
        field_c = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="field_c",
            field_type=FieldType.TEXT,
            display_order=30,
        )
        field_a = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="field_a",
            field_type=FieldType.TEXT,
            display_order=10,
        )
        field_b = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="field_b",
            field_type=FieldType.TEXT,
            display_order=20,
        )
        # Add in random order
        async_session.add_all([field_c, field_a, field_b])
        await async_session.commit()

        result = await registry.get_effective_fields(
            model_class=RegistryTestAccount,
            source_id=org_id,
            view="list",
        )

        # Verify fields are ordered by display_order
        org_fields = result["by_source"]["org"]
        field_names = [f["field"] for f in org_fields]
        assert field_names == ["field_a", "field_b", "field_c"]


@pytest.mark.unit
class TestFieldRegistryGetFieldDefinition:
    """Tests for FieldRegistry.get_field_definition()."""

    async def test_get_field_definition_found(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_field_definition returns the correct definition."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create field definition
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="region",
            field_type=FieldType.SELECT,
            choices=["West", "East"],
        )
        async_session.add(field_def)
        await async_session.commit()

        # Get field definition
        result = await registry.get_field_definition(
            entity_type="test_registry_accounts",
            field_name="region",
            source_type="org",
            source_id=org_id,
        )

        assert result is not None
        assert result.field_name == "region"
        assert result.field_type == FieldType.SELECT
        assert result.choices == ["West", "East"]

    async def test_get_field_definition_not_found(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_field_definition returns None when not found."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        result = await registry.get_field_definition(
            entity_type="test_registry_accounts",
            field_name="nonexistent",
            source_type="org",
            source_id=org_id,
        )

        assert result is None

    async def test_get_field_definition_wrong_source_id(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_field_definition with wrong source_id returns None."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()
        other_org_id = uuid4()

        # Create field for org_id
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="region",
            field_type=FieldType.TEXT,
        )
        async_session.add(field_def)
        await async_session.commit()

        # Try to get with different org_id
        result = await registry.get_field_definition(
            entity_type="test_registry_accounts",
            field_name="region",
            source_type="org",
            source_id=other_org_id,
        )

        assert result is None


@pytest.mark.unit
class TestFieldRegistryValidateFieldValues:
    """Tests for FieldRegistry.validate_field_values()."""

    async def test_validate_field_values_success(
        self, async_session: AsyncSession
    ) -> None:
        """Test validate_field_values with valid values."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create field definitions
        region_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="region",
            field_type=FieldType.SELECT,
            choices=["West", "East", "Central"],
        )
        score_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="score",
            field_type=FieldType.NUMBER,
            validation_rules={"min": 0, "max": 100},
        )
        async_session.add_all([region_field, score_field])
        await async_session.commit()

        # Validate values
        values = {"region": "West", "score": 85}
        result = await registry.validate_field_values(
            entity_type="test_registry_accounts",
            source_id=org_id,
            values=values,
            source_type="org",
        )

        assert result["region"] == "West"
        assert result["score"] == 85

    async def test_validate_field_values_coerces_types(
        self, async_session: AsyncSession
    ) -> None:
        """Test validate_field_values coerces values to correct types."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create number field
        score_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="score",
            field_type=FieldType.NUMBER,
        )
        async_session.add(score_field)
        await async_session.commit()

        # Pass string that can be coerced to number
        values = {"score": "42"}
        result = await registry.validate_field_values(
            entity_type="test_registry_accounts",
            source_id=org_id,
            values=values,
            source_type="org",
        )

        assert result["score"] == 42
        assert isinstance(result["score"], int)

    async def test_validate_field_values_invalid_choice(
        self, async_session: AsyncSession
    ) -> None:
        """Test validate_field_values raises error for invalid choice."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create SELECT field
        region_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="region",
            field_type=FieldType.SELECT,
            choices=["West", "East", "Central"],
        )
        async_session.add(region_field)
        await async_session.commit()

        # Try to set invalid choice
        values = {"region": "North"}
        with pytest.raises(FieldValidationError) as exc_info:
            await registry.validate_field_values(
                entity_type="test_registry_accounts",
                source_id=org_id,
                values=values,
                source_type="org",
            )

        assert "region" in str(exc_info.value)
        assert "West, East, Central" in str(exc_info.value)

    async def test_validate_field_values_violates_constraint(
        self, async_session: AsyncSession
    ) -> None:
        """Test validate_field_values raises error when constraint violated."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create number field with constraints
        score_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="score",
            field_type=FieldType.NUMBER,
            validation_rules={"min": 0, "max": 100},
        )
        async_session.add(score_field)
        await async_session.commit()

        # Try to set value outside range
        values = {"score": 150}
        with pytest.raises(FieldValidationError) as exc_info:
            await registry.validate_field_values(
                entity_type="test_registry_accounts",
                source_id=org_id,
                values=values,
                source_type="org",
            )

        assert "score" in str(exc_info.value)
        assert "100" in str(exc_info.value)

    async def test_validate_field_values_unknown_field_ignored(
        self, async_session: AsyncSession
    ) -> None:
        """Test validate_field_values ignores unknown fields."""
        registry = FieldRegistry(async_session)
        org_id = uuid4()

        # Create one field definition
        region_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=org_id,
            entity_type="test_registry_accounts",
            field_name="region",
            field_type=FieldType.TEXT,
        )
        async_session.add(region_field)
        await async_session.commit()

        # Include unknown field in values
        values = {"region": "West", "unknown_field": "some value"}
        result = await registry.validate_field_values(
            entity_type="test_registry_accounts",
            source_id=org_id,
            values=values,
            source_type="org",
        )

        # Known field is validated, unknown field is ignored
        assert "region" in result
        assert "unknown_field" not in result
