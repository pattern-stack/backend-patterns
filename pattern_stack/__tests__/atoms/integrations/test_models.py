"""Tests for SyncRecord model."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from pattern_stack.atoms.integrations import SyncRecord, SyncStatus


@pytest.mark.asyncio
class TestSyncRecord:
    """Tests for SyncRecord model operations."""

    async def test_create_sync_record(self, db):
        """Can create a sync record."""
        record = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            provider="jira",
            external_id="PROJ-123",
            status=SyncStatus.PENDING.value,
        )
        db.add(record)
        await db.flush()

        assert record.id is not None
        assert record.entity_type == "Contact"
        assert record.provider == "jira"
        assert record.external_id == "PROJ-123"
        assert record.status == "pending"
        assert record.created_at is not None

    async def test_sync_record_defaults(self, db):
        """Sync record has expected defaults."""
        record = SyncRecord(
            entity_type="Deal",
            entity_id=uuid4(),
            provider="salesforce",
            external_id="SF-456",
        )
        db.add(record)
        await db.flush()

        assert record.status == "pending"
        assert record.error_count == 0
        assert record.last_error is None
        assert record.synced_at is None
        assert record.last_job_id is None

    async def test_sync_record_unique_constraint(self, db):
        """Cannot create duplicate sync records for same entity."""
        entity_id = uuid4()

        record1 = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            provider="jira",
            external_id="PROJ-123",
        )
        db.add(record1)
        await db.flush()

        # Try to create another record for same entity
        record2 = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            provider="salesforce",  # Different provider
            external_id="SF-456",
        )
        db.add(record2)

        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_different_entities_can_have_sync_records(self, db):
        """Different entities can each have their own sync record."""
        record1 = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            provider="jira",
            external_id="PROJ-123",
        )
        record2 = SyncRecord(
            entity_type="Deal",
            entity_id=uuid4(),
            provider="jira",
            external_id="PROJ-456",
        )

        db.add_all([record1, record2])
        await db.flush()

        assert record1.id != record2.id

    async def test_sync_record_with_job_reference(self, db):
        """Sync record can reference a job."""
        job_id = uuid4()
        record = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            provider="jira",
            external_id="PROJ-123",
            last_job_id=job_id,
        )
        db.add(record)
        await db.flush()

        assert record.last_job_id == job_id

    async def test_sync_record_error_state(self, db):
        """Sync record can track error state."""
        record = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            provider="jira",
            external_id="PROJ-123",
            status=SyncStatus.ERROR.value,
            last_error="Connection timeout",
            error_count=3,
        )
        db.add(record)
        await db.flush()

        assert record.status == "error"
        assert record.last_error == "Connection timeout"
        assert record.error_count == 3

    async def test_sync_record_synced_state(self, db):
        """Sync record can track synced state."""
        now = datetime.now(UTC)
        record = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            provider="jira",
            external_id="PROJ-123",
            status=SyncStatus.SYNCED.value,
            synced_at=now,
        )
        db.add(record)
        await db.flush()

        assert record.status == "synced"
        assert record.synced_at is not None

    async def test_query_by_external_id(self, db):
        """Can query sync record by provider and external_id."""
        entity_id = uuid4()
        record = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            provider="jira",
            external_id="PROJ-123",
        )
        db.add(record)
        await db.flush()

        # Query by external ID
        stmt = select(SyncRecord).where(
            SyncRecord.provider == "jira",
            SyncRecord.external_id == "PROJ-123",
        )
        result = await db.execute(stmt)
        found = result.scalar_one_or_none()

        assert found is not None
        assert found.entity_id == entity_id

    async def test_query_by_entity(self, db):
        """Can query sync record by entity_type and entity_id."""
        entity_id = uuid4()
        record = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            provider="jira",
            external_id="PROJ-123",
        )
        db.add(record)
        await db.flush()

        # Query by entity
        stmt = select(SyncRecord).where(
            SyncRecord.entity_type == "Contact",
            SyncRecord.entity_id == entity_id,
        )
        result = await db.execute(stmt)
        found = result.scalar_one_or_none()

        assert found is not None
        assert found.external_id == "PROJ-123"

    async def test_sync_record_repr(self, db):
        """Sync record has useful repr."""
        entity_id = uuid4()
        record = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            provider="jira",
            external_id="PROJ-123",
            status="synced",
        )

        repr_str = repr(record)
        assert "SyncRecord" in repr_str
        assert "Contact" in repr_str
        assert "jira" in repr_str
        assert "PROJ-123" in repr_str
        assert "synced" in repr_str
