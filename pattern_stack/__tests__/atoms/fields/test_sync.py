"""Tests for ExternalSyncService.

This module tests the ExternalSyncService which handles syncing external
integration data with conflict resolution and fixed field mapping.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin
from pattern_stack.atoms.fields.models import ExternalFieldMapping, FieldDefinition
from pattern_stack.atoms.fields.sync import ExternalSyncService
from pattern_stack.atoms.fields.types import (
    ConflictResolution,
    FieldType,
    FixedFieldSync,
    SourceType,
    SyncDirection,
)
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field


# Test model with ExtensibleFieldsMixin for sync testing
class SyncTestAccount(BasePattern, ExtensibleFieldsMixin):
    """Test model for sync testing."""

    __tablename__ = "test_sync_accounts"

    class Pattern:
        """Pattern configuration."""

        entity = "test_sync_account"
        reference_prefix = "TSACC"

    name = Field(str, required=True, max_length=100)
    email = Field(str, required=True, max_length=255)
    industry = Field(str, nullable=True, max_length=100)


@pytest.mark.unit
class TestExternalSyncServiceSyncInbound:
    """Tests for ExternalSyncService.sync_inbound()."""

    async def test_sync_inbound_basic(self, async_session: AsyncSession) -> None:
        """Test basic inbound sync stores values in external_fields."""
        sync_service = ExternalSyncService(async_session)
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Create external field definition
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type="salesforce",
        )
        async_session.add(field_def)
        await async_session.commit()

        # Sync external data
        external_data = {"Score__c": 85}
        result = await sync_service.sync_inbound(
            entity=account,
            integration_type="salesforce",
            external_data=external_data,
        )

        # Verify sync result
        assert result.success is True
        assert "sf_score" in result.fields_updated
        assert len(result.fields_skipped) == 0
        assert len(result.errors) == 0

        # Verify data stored in external_fields
        assert "salesforce" in account.external_fields
        assert account.external_fields["salesforce"]["sf_score"] == 85

    async def test_sync_inbound_with_mapping(self, async_session: AsyncSession) -> None:
        """Test inbound sync uses field mapping to translate field names."""
        sync_service = ExternalSyncService(async_session)
        integration_id = uuid4()
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Create field definition and mapping
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="lead_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type="salesforce",
        )
        mapping = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="test_sync_accounts",
            external_field="Score__c",
        )
        async_session.add_all([field_def, mapping])
        await async_session.commit()

        # Sync external data
        external_data = {"Score__c": 90}
        result = await sync_service.sync_inbound(
            entity=account,
            integration_type="salesforce",
            external_data=external_data,
        )

        assert result.success is True
        assert account.external_fields["salesforce"]["lead_score"] == 90

    async def test_sync_inbound_to_fixed_field_always(
        self, async_session: AsyncSession
    ) -> None:
        """Test sync to fixed field with ALWAYS policy."""
        sync_service = ExternalSyncService(async_session)
        integration_id = uuid4()
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            industry="Technology",  # Existing value
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Create mapping that also maps to fixed field
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_industry",
            field_type=FieldType.TEXT,
            external_field_id="Industry",
            integration_type="salesforce",
        )
        mapping = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="test_sync_accounts",
            external_field="Industry",
            also_maps_to_fixed="industry",
            fixed_field_sync=FixedFieldSync.ALWAYS,
        )
        async_session.add_all([field_def, mapping])
        await async_session.commit()

        # Sync external data
        external_data = {"Industry": "Healthcare"}
        await sync_service.sync_inbound(
            entity=account,
            integration_type="salesforce",
            external_data=external_data,
        )

        # Verify both external_fields and fixed field updated
        assert account.external_fields["salesforce"]["sf_industry"] == "Healthcare"
        assert account.industry == "Healthcare"  # Fixed field updated

    async def test_sync_inbound_to_fixed_field_on_create(
        self, async_session: AsyncSession
    ) -> None:
        """Test sync to fixed field with ON_CREATE policy only updates when null."""
        sync_service = ExternalSyncService(async_session)
        integration_id = uuid4()
        org_id = uuid4()

        # Create test entity with existing industry
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            industry="Technology",  # Pre-existing value
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Create mapping with ON_CREATE policy
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_industry",
            field_type=FieldType.TEXT,
            external_field_id="Industry",
            integration_type="salesforce",
        )
        mapping = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="test_sync_accounts",
            external_field="Industry",
            also_maps_to_fixed="industry",
            fixed_field_sync=FixedFieldSync.ON_CREATE,
        )
        async_session.add_all([field_def, mapping])
        await async_session.commit()

        # Sync external data
        external_data = {"Industry": "Healthcare"}
        await sync_service.sync_inbound(
            entity=account,
            integration_type="salesforce",
            external_data=external_data,
        )

        # Verify external_fields updated but fixed field NOT updated (already had value)
        assert account.external_fields["salesforce"]["sf_industry"] == "Healthcare"
        assert account.industry == "Technology"  # Unchanged

    async def test_sync_inbound_to_fixed_field_never(
        self, async_session: AsyncSession
    ) -> None:
        """Test sync with NEVER policy doesn't update fixed field."""
        sync_service = ExternalSyncService(async_session)
        integration_id = uuid4()
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            industry=None,  # No existing value
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Create mapping with NEVER policy
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_industry",
            field_type=FieldType.TEXT,
            external_field_id="Industry",
            integration_type="salesforce",
        )
        mapping = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="test_sync_accounts",
            external_field="Industry",
            also_maps_to_fixed="industry",
            fixed_field_sync=FixedFieldSync.NEVER,
        )
        async_session.add_all([field_def, mapping])
        await async_session.commit()

        # Sync external data
        external_data = {"Industry": "Healthcare"}
        await sync_service.sync_inbound(
            entity=account,
            integration_type="salesforce",
            external_data=external_data,
        )

        # Verify external_fields updated but fixed field NOT updated
        assert account.external_fields["salesforce"]["sf_industry"] == "Healthcare"
        assert account.industry is None  # Unchanged

    async def test_sync_inbound_with_transform_config(
        self, async_session: AsyncSession
    ) -> None:
        """Test sync applies transform_config to values."""
        sync_service = ExternalSyncService(async_session)
        integration_id = uuid4()
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Create mapping with transform config
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="priority",
            field_type=FieldType.TEXT,
            external_field_id="Priority__c",
            integration_type="salesforce",
        )
        mapping = ExternalFieldMapping(
            integration_id=integration_id,
            integration_type="salesforce",
            entity_type="test_sync_accounts",
            external_field="Priority__c",
            transform_config={
                "type": "mapping",
                "map": {"1": "Low", "2": "Medium", "3": "High"},
            },
        )
        async_session.add_all([field_def, mapping])
        await async_session.commit()

        # Sync external data with numeric priority
        external_data = {"Priority__c": "2"}
        await sync_service.sync_inbound(
            entity=account,
            integration_type="salesforce",
            external_data=external_data,
        )

        # Verify value was transformed
        assert account.external_fields["salesforce"]["priority"] == "Medium"

    async def test_sync_inbound_multiple_fields(
        self, async_session: AsyncSession
    ) -> None:
        """Test syncing multiple fields at once."""
        sync_service = ExternalSyncService(async_session)
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Create multiple field definitions
        field1 = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type="salesforce",
        )
        field2 = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_status",
            field_type=FieldType.TEXT,
            external_field_id="Status__c",
            integration_type="salesforce",
        )
        async_session.add_all([field1, field2])
        await async_session.commit()

        # Sync multiple fields
        external_data = {"Score__c": 95, "Status__c": "Active"}
        result = await sync_service.sync_inbound(
            entity=account,
            integration_type="salesforce",
            external_data=external_data,
        )

        assert result.success is True
        assert len(result.fields_updated) == 2
        assert account.external_fields["salesforce"]["sf_score"] == 95
        assert account.external_fields["salesforce"]["sf_status"] == "Active"

    async def test_sync_inbound_validation_error(
        self, async_session: AsyncSession
    ) -> None:
        """Test sync handles validation errors gracefully."""
        sync_service = ExternalSyncService(async_session)
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Create field with validation rules
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type="salesforce",
            validation_rules={"min": 0, "max": 100},
        )
        async_session.add(field_def)
        await async_session.commit()

        # Try to sync invalid value
        external_data = {"Score__c": 150}  # Out of range
        result = await sync_service.sync_inbound(
            entity=account,
            integration_type="salesforce",
            external_data=external_data,
        )

        # Verify error recorded
        assert result.success is False
        assert len(result.errors) > 0
        assert "sf_score" in result.fields_skipped

    async def test_sync_inbound_unknown_integration_type(
        self, async_session: AsyncSession
    ) -> None:
        """Test sync rejects unknown integration types."""
        sync_service = ExternalSyncService(async_session)

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={},
        )
        async_session.add(account)
        await async_session.commit()

        # Try to sync with unknown integration type
        external_data = {"SomeField": "value"}
        with pytest.raises(ValueError) as exc_info:
            await sync_service.sync_inbound(
                entity=account,
                integration_type="unknown_integration",
                external_data=external_data,
            )

        assert "unknown integration type" in str(exc_info.value).lower()
        assert "known types" in str(exc_info.value).lower()


@pytest.mark.unit
class TestExternalSyncServiceSyncOutbound:
    """Tests for ExternalSyncService.sync_outbound()."""

    async def test_sync_outbound_basic(self, async_session: AsyncSession) -> None:
        """Test basic outbound sync returns external field values."""
        sync_service = ExternalSyncService(async_session)
        org_id = uuid4()

        # Create test entity with external fields
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={"salesforce": {"sf_score": 85, "sf_status": "Active"}},
        )
        async_session.add(account)
        await async_session.commit()

        # Create field definitions with OUTBOUND sync direction
        field1 = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type="salesforce",
            sync_direction=SyncDirection.OUTBOUND,
        )
        field2 = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_status",
            field_type=FieldType.TEXT,
            external_field_id="Status__c",
            integration_type="salesforce",
            sync_direction=SyncDirection.OUTBOUND,
        )
        async_session.add_all([field1, field2])
        await async_session.commit()

        # Get outbound data
        result = await sync_service.sync_outbound(
            entity=account,
            integration_type="salesforce",
        )

        # Verify external field names mapped correctly
        assert result["Score__c"] == 85
        assert result["Status__c"] == "Active"

    async def test_sync_outbound_bidirectional_included(
        self, async_session: AsyncSession
    ) -> None:
        """Test outbound sync includes BIDIRECTIONAL fields."""
        sync_service = ExternalSyncService(async_session)
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={"salesforce": {"sf_score": 90}},
        )
        async_session.add(account)
        await async_session.commit()

        # Create field with BIDIRECTIONAL sync
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_score",
            field_type=FieldType.NUMBER,
            external_field_id="Score__c",
            integration_type="salesforce",
            sync_direction=SyncDirection.BIDIRECTIONAL,
        )
        async_session.add(field_def)
        await async_session.commit()

        result = await sync_service.sync_outbound(
            entity=account,
            integration_type="salesforce",
        )

        assert result["Score__c"] == 90

    async def test_sync_outbound_inbound_excluded(
        self, async_session: AsyncSession
    ) -> None:
        """Test outbound sync excludes INBOUND-only fields."""
        sync_service = ExternalSyncService(async_session)
        org_id = uuid4()

        # Create test entity
        account = SyncTestAccount(
            name="Acme Corp",
            email="contact@acme.com",
            org_fields={},
            user_fields={},
            external_fields={"salesforce": {"sf_readonly": "value"}},
        )
        async_session.add(account)
        await async_session.commit()

        # Create field with INBOUND-only sync
        field_def = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=org_id,
            entity_type="test_sync_accounts",
            field_name="sf_readonly",
            field_type=FieldType.TEXT,
            external_field_id="ReadOnly__c",
            integration_type="salesforce",
            sync_direction=SyncDirection.INBOUND,
        )
        async_session.add(field_def)
        await async_session.commit()

        result = await sync_service.sync_outbound(
            entity=account,
            integration_type="salesforce",
        )

        # INBOUND field should not be included
        assert "ReadOnly__c" not in result


@pytest.mark.unit
class TestExternalSyncServiceResolveConflict:
    """Tests for ExternalSyncService.resolve_conflict()."""

    async def test_resolve_conflict_external_wins(
        self, async_session: AsyncSession
    ) -> None:
        """Test EXTERNAL_WINS conflict resolution."""
        sync_service = ExternalSyncService(async_session)

        local_value = "Local"
        external_value = "External"

        result, reason = await sync_service.resolve_conflict(
            local_value=local_value,
            external_value=external_value,
            resolution=ConflictResolution.EXTERNAL_WINS,
        )

        assert result == "External"
        assert "external" in reason.lower()

    async def test_resolve_conflict_local_wins(
        self, async_session: AsyncSession
    ) -> None:
        """Test LOCAL_WINS conflict resolution."""
        sync_service = ExternalSyncService(async_session)

        local_value = "Local"
        external_value = "External"

        result, reason = await sync_service.resolve_conflict(
            local_value=local_value,
            external_value=external_value,
            resolution=ConflictResolution.LOCAL_WINS,
        )

        assert result == "Local"
        assert "local" in reason.lower()

    async def test_resolve_conflict_newest_wins_external(
        self, async_session: AsyncSession
    ) -> None:
        """Test NEWEST_WINS with external more recent."""
        sync_service = ExternalSyncService(async_session)

        local_updated = datetime(2025, 1, 1, 12, 0, 0, tzinfo=UTC)
        external_updated = datetime(2025, 1, 2, 12, 0, 0, tzinfo=UTC)  # Newer

        result, reason = await sync_service.resolve_conflict(
            local_value="Local",
            external_value="External",
            resolution=ConflictResolution.NEWEST_WINS,
            local_updated_at=local_updated,
            external_updated_at=external_updated,
        )

        assert result == "External"
        assert "newest" in reason.lower() or "recent" in reason.lower()

    async def test_resolve_conflict_newest_wins_local(
        self, async_session: AsyncSession
    ) -> None:
        """Test NEWEST_WINS with local more recent."""
        sync_service = ExternalSyncService(async_session)

        local_updated = datetime(2025, 1, 2, 12, 0, 0, tzinfo=UTC)  # Newer
        external_updated = datetime(2025, 1, 1, 12, 0, 0, tzinfo=UTC)

        result, reason = await sync_service.resolve_conflict(
            local_value="Local",
            external_value="External",
            resolution=ConflictResolution.NEWEST_WINS,
            local_updated_at=local_updated,
            external_updated_at=external_updated,
        )

        assert result == "Local"
        assert "newest" in reason.lower() or "recent" in reason.lower()

    async def test_resolve_conflict_newest_wins_no_timestamps(
        self, async_session: AsyncSession
    ) -> None:
        """Test NEWEST_WINS defaults to external when no timestamps."""
        sync_service = ExternalSyncService(async_session)

        result, _reason = await sync_service.resolve_conflict(
            local_value="Local",
            external_value="External",
            resolution=ConflictResolution.NEWEST_WINS,
            local_updated_at=None,
            external_updated_at=None,
        )

        # Should default to external when timestamps unavailable
        assert result == "External"

    async def test_resolve_conflict_manual(self, async_session: AsyncSession) -> None:
        """Test MANUAL conflict resolution requires manual intervention."""
        sync_service = ExternalSyncService(async_session)

        result, reason = await sync_service.resolve_conflict(
            local_value="Local",
            external_value="External",
            resolution=ConflictResolution.MANUAL,
        )

        # MANUAL should return external value but indicate manual review needed
        assert result == "External"
        assert "manual" in reason.lower() or "review" in reason.lower()
