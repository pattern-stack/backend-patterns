"""Tests for Connection and SyncRecord models."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from pattern_stack.atoms.integrations import (
    Connection,
    SyncRecord,
    SyncStatus,
    WebhookEvent,
    encrypt_config,
    generate_key,
)


@pytest.fixture
def encryption_key() -> bytes:
    """Generate an encryption key for testing."""
    return generate_key()


@pytest.fixture
def sample_config(encryption_key: bytes) -> bytes:
    """Create sample encrypted config."""
    return encrypt_config(
        {"api_key": "test_key", "base_url": "https://api.test"}, encryption_key
    )


@pytest.mark.asyncio
class TestConnection:
    """Tests for Connection model operations."""

    async def test_create_connection(self, db, sample_config):
        """Can create a connection."""
        connection = Connection(
            provider_type="linear",
            name="Engineering Linear",
            webhook_path="eng_linear_abc123",
            config_encrypted=sample_config,
            enabled=True,
        )
        db.add(connection)
        await db.flush()

        assert connection.id is not None
        assert connection.provider_type == "linear"
        assert connection.name == "Engineering Linear"
        assert connection.webhook_path == "eng_linear_abc123"
        assert connection.config_encrypted == sample_config
        assert connection.enabled is True
        assert connection.created_at is not None

    async def test_connection_defaults(self, db, sample_config):
        """Connection has expected defaults."""
        connection = Connection(
            provider_type="jira",
            name="Sales Jira",
            webhook_path="sales_jira",
            config_encrypted=sample_config,
        )
        db.add(connection)
        await db.flush()

        # enabled defaults to True
        assert connection.enabled is True

    async def test_connection_unique_webhook_path(self, db, sample_config):
        """Cannot create connections with duplicate webhook_path."""
        conn1 = Connection(
            provider_type="linear",
            name="Connection 1",
            webhook_path="shared_path",
            config_encrypted=sample_config,
        )
        db.add(conn1)
        await db.flush()

        conn2 = Connection(
            provider_type="jira",
            name="Connection 2",
            webhook_path="shared_path",  # Duplicate!
            config_encrypted=sample_config,
        )
        db.add(conn2)

        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_multiple_connections_same_provider(self, db, sample_config):
        """Can have multiple connections of the same provider type."""
        conn1 = Connection(
            provider_type="linear",
            name="Engineering Linear",
            webhook_path="eng_linear",
            config_encrypted=sample_config,
        )
        conn2 = Connection(
            provider_type="linear",
            name="Design Linear",
            webhook_path="design_linear",
            config_encrypted=sample_config,
        )
        conn3 = Connection(
            provider_type="linear",
            name="Sales Linear",
            webhook_path="sales_linear",
            config_encrypted=sample_config,
        )

        db.add_all([conn1, conn2, conn3])
        await db.flush()

        # All three connections should have unique IDs
        assert conn1.id != conn2.id != conn3.id
        assert (
            conn1.provider_type
            == conn2.provider_type
            == conn3.provider_type
            == "linear"
        )

    async def test_connection_can_be_disabled(self, db, sample_config):
        """Can create a disabled connection."""
        connection = Connection(
            provider_type="linear",
            name="Disabled Connection",
            webhook_path="disabled_conn",
            config_encrypted=sample_config,
            enabled=False,
        )
        db.add(connection)
        await db.flush()

        assert connection.enabled is False

    async def test_query_connections_by_provider_type(self, db, sample_config):
        """Can query connections by provider type."""
        linear_conn = Connection(
            provider_type="linear",
            name="Linear Connection",
            webhook_path="linear_conn",
            config_encrypted=sample_config,
        )
        jira_conn = Connection(
            provider_type="jira",
            name="Jira Connection",
            webhook_path="jira_conn",
            config_encrypted=sample_config,
        )

        db.add_all([linear_conn, jira_conn])
        await db.flush()

        # Query by provider type
        stmt = select(Connection).where(Connection.provider_type == "linear")
        result = await db.execute(stmt)
        found = result.scalars().all()

        assert len(found) == 1
        assert found[0].name == "Linear Connection"

    async def test_query_connection_by_webhook_path(self, db, sample_config):
        """Can query connection by webhook_path."""
        connection = Connection(
            provider_type="linear",
            name="Test Connection",
            webhook_path="unique_webhook_path",
            config_encrypted=sample_config,
        )
        db.add(connection)
        await db.flush()

        # Query by webhook_path
        stmt = select(Connection).where(
            Connection.webhook_path == "unique_webhook_path"
        )
        result = await db.execute(stmt)
        found = result.scalar_one_or_none()

        assert found is not None
        assert found.name == "Test Connection"


@pytest.mark.asyncio
class TestSyncRecord:
    """Tests for SyncRecord model operations."""

    @pytest.fixture
    async def test_connection(self, db, sample_config):
        """Create a test connection for sync records."""
        connection = Connection(
            provider_type="jira",
            name="Test Jira",
            webhook_path="test_jira_sync",
            config_encrypted=sample_config,
        )
        db.add(connection)
        await db.flush()
        return connection

    async def test_create_sync_record(self, db, test_connection):
        """Can create a sync record."""
        record = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            connection_id=test_connection.id,
            external_id="PROJ-123",
            status=SyncStatus.PENDING.value,
        )
        db.add(record)
        await db.flush()

        assert record.id is not None
        assert record.entity_type == "Contact"
        assert record.connection_id == test_connection.id
        assert record.external_id == "PROJ-123"
        assert record.status == "pending"
        assert record.created_at is not None

    async def test_sync_record_defaults(self, db, test_connection):
        """Sync record has expected defaults."""
        record = SyncRecord(
            entity_type="Deal",
            entity_id=uuid4(),
            connection_id=test_connection.id,
            external_id="SF-456",
        )
        db.add(record)
        await db.flush()

        assert record.status == "pending"
        assert record.error_count == 0
        assert record.last_error is None
        assert record.synced_at is None
        assert record.last_job_id is None

    async def test_sync_record_unique_constraint(self, db, test_connection):
        """Cannot create duplicate sync records for same entity+connection."""
        entity_id = uuid4()

        record1 = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            connection_id=test_connection.id,
            external_id="PROJ-123",
        )
        db.add(record1)
        await db.flush()

        # Try to create another record for same entity AND same connection
        record2 = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            connection_id=test_connection.id,  # Same connection
            external_id="PROJ-456",
        )
        db.add(record2)

        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_same_entity_different_connections(
        self, db, sample_config, test_connection
    ):
        """Same entity can have sync records for different connections."""
        # Create a second connection
        conn2 = Connection(
            provider_type="salesforce",
            name="Salesforce Connection",
            webhook_path="salesforce_conn",
            config_encrypted=sample_config,
        )
        db.add(conn2)
        await db.flush()

        entity_id = uuid4()

        # Create sync record for first connection
        record1 = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            connection_id=test_connection.id,
            external_id="JIRA-123",
        )
        # Create sync record for second connection - same entity, different connection
        record2 = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            connection_id=conn2.id,
            external_id="SF-456",
        )

        db.add_all([record1, record2])
        await db.flush()

        # Both records should be created successfully
        assert record1.id != record2.id
        assert record1.entity_id == record2.entity_id
        assert record1.connection_id != record2.connection_id

    async def test_different_entities_can_have_sync_records(self, db, test_connection):
        """Different entities can each have their own sync record."""
        record1 = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            connection_id=test_connection.id,
            external_id="PROJ-123",
        )
        record2 = SyncRecord(
            entity_type="Deal",
            entity_id=uuid4(),
            connection_id=test_connection.id,
            external_id="PROJ-456",
        )

        db.add_all([record1, record2])
        await db.flush()

        assert record1.id != record2.id

    async def test_sync_record_with_job_reference(self, db, test_connection):
        """Sync record can reference a job."""
        job_id = uuid4()
        record = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            connection_id=test_connection.id,
            external_id="PROJ-123",
            last_job_id=job_id,
        )
        db.add(record)
        await db.flush()

        assert record.last_job_id == job_id

    async def test_sync_record_error_state(self, db, test_connection):
        """Sync record can track error state."""
        record = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            connection_id=test_connection.id,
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

    async def test_sync_record_synced_state(self, db, test_connection):
        """Sync record can track synced state."""
        now = datetime.now(UTC)
        record = SyncRecord(
            entity_type="Contact",
            entity_id=uuid4(),
            connection_id=test_connection.id,
            external_id="PROJ-123",
            status=SyncStatus.SYNCED.value,
            synced_at=now,
        )
        db.add(record)
        await db.flush()

        assert record.status == "synced"
        assert record.synced_at is not None

    async def test_query_by_external_id(self, db, test_connection):
        """Can query sync record by connection_id and external_id."""
        entity_id = uuid4()
        record = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            connection_id=test_connection.id,
            external_id="PROJ-123",
        )
        db.add(record)
        await db.flush()

        # Query by external ID and connection
        stmt = select(SyncRecord).where(
            SyncRecord.connection_id == test_connection.id,
            SyncRecord.external_id == "PROJ-123",
        )
        result = await db.execute(stmt)
        found = result.scalar_one_or_none()

        assert found is not None
        assert found.entity_id == entity_id

    async def test_query_by_entity(self, db, test_connection):
        """Can query sync record by entity_type and entity_id."""
        entity_id = uuid4()
        record = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            connection_id=test_connection.id,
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

    async def test_sync_record_repr(self, db, test_connection):
        """Sync record has useful repr."""
        entity_id = uuid4()
        record = SyncRecord(
            entity_type="Contact",
            entity_id=entity_id,
            connection_id=test_connection.id,
            external_id="PROJ-123",
            status="synced",
        )

        repr_str = repr(record)
        assert "SyncRecord" in repr_str
        assert "Contact" in repr_str
        assert "connection_id=" in repr_str
        assert "PROJ-123" in repr_str
        assert "synced" in repr_str


class TestWebhookEventModel:
    """Tests for WebhookEvent infrastructure model."""

    def test_webhook_event_table_exists(self):
        """WebhookEvent table has correct name."""
        assert WebhookEvent.__tablename__ == "webhook_events"

    def test_webhook_event_has_required_columns(self):
        """WebhookEvent has all required columns."""
        columns = {c.name for c in WebhookEvent.__table__.columns}
        required = {
            "id",
            "connection_id",
            "webhook_id",
            "event_type",
            "received_at",
            "status",
            "job_id",
        }
        assert required.issubset(columns)

    def test_webhook_event_idempotency_index(self):
        """WebhookEvent has unique constraint for idempotency."""
        constraint_names = [c.name for c in WebhookEvent.__table__.constraints]
        assert "uq_webhook_event_idempotency" in constraint_names

    @pytest.mark.asyncio
    async def test_webhook_event_creation(self, db, sample_config):
        """Can create a webhook event."""
        # Create a connection first
        connection = Connection(
            provider_type="test",
            name="Test Connection",
            webhook_path="webhook_test_path",
            config_encrypted=sample_config,
        )
        db.add(connection)
        await db.flush()

        event = WebhookEvent(
            connection_id=connection.id,
            webhook_id="wh_model_test_001",
            event_type="issue.created",
            payload_hash="abc123def456",
            status="received",
        )
        db.add(event)
        await db.flush()

        assert event.id is not None
        assert event.connection_id == connection.id
        assert event.webhook_id == "wh_model_test_001"
        assert event.event_type == "issue.created"
        assert event.status == "received"
        assert event.received_at is not None

    @pytest.mark.asyncio
    async def test_webhook_event_unique_constraint(self, db, sample_config):
        """Cannot create duplicate webhook events for same connection."""
        # Create a connection first
        connection = Connection(
            provider_type="test",
            name="Unique Test Connection",
            webhook_path="unique_webhook_test",
            config_encrypted=sample_config,
        )
        db.add(connection)
        await db.flush()

        event1 = WebhookEvent(
            connection_id=connection.id,
            webhook_id="duplicate_wh_001",
            event_type="issue.created",
            status="received",
        )
        db.add(event1)
        await db.flush()

        event2 = WebhookEvent(
            connection_id=connection.id,
            webhook_id="duplicate_wh_001",  # Same webhook_id
            event_type="issue.updated",
            status="received",
        )
        db.add(event2)

        with pytest.raises(IntegrityError):
            await db.flush()


@pytest.mark.asyncio
class TestConnectionWebhookPathValidation:
    """Tests for webhook_path URL-safety validation."""

    async def test_valid_webhook_paths(self, db, sample_config):
        """Valid webhook paths are accepted."""
        valid_paths = [
            ("eng_linear", "underscore"),
            ("eng-linear", "hyphen"),
            ("eng_linear_123", "numbers"),
            ("EngLinear", "mixed case"),
            ("a", "single char"),
            ("a1b2c3", "alphanumeric"),
            ("test-webhook-path", "multiple hyphens"),
            ("X123", "start with letter"),
            ("9abc", "start with number"),
        ]
        for path, description in valid_paths:
            conn = Connection(
                provider_type="test",
                name=f"Test {description}",
                webhook_path=path,
                config_encrypted=sample_config,
            )
            db.add(conn)
        await db.flush()  # Should not raise

    async def test_invalid_webhook_path_leading_underscore(self, db, sample_config):
        """Webhook path cannot start with underscore."""
        await db.rollback()  # Clear any pending state
        conn = Connection(
            provider_type="test",
            name="Test",
            webhook_path="_invalid_start",
            config_encrypted=sample_config,
        )
        db.add(conn)
        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_invalid_webhook_path_leading_hyphen(self, db, sample_config):
        """Webhook path cannot start with hyphen."""
        await db.rollback()
        conn = Connection(
            provider_type="test",
            name="Test",
            webhook_path="-invalid-start",
            config_encrypted=sample_config,
        )
        db.add(conn)
        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_invalid_webhook_path_special_chars(self, db, sample_config):
        """Webhook path cannot contain special characters."""
        await db.rollback()
        conn = Connection(
            provider_type="test",
            name="Test",
            webhook_path="invalid/path",
            config_encrypted=sample_config,
        )
        db.add(conn)
        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_invalid_webhook_path_spaces(self, db, sample_config):
        """Webhook path cannot contain spaces."""
        await db.rollback()
        conn = Connection(
            provider_type="test",
            name="Test",
            webhook_path="invalid path",
            config_encrypted=sample_config,
        )
        db.add(conn)
        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_invalid_webhook_path_dot(self, db, sample_config):
        """Webhook path cannot contain dots."""
        await db.rollback()
        conn = Connection(
            provider_type="test",
            name="Test",
            webhook_path="invalid.path",
            config_encrypted=sample_config,
        )
        db.add(conn)
        with pytest.raises(IntegrityError):
            await db.flush()


@pytest.mark.asyncio
class TestConnectionConfigSizeLimit:
    """Tests for config_encrypted size validation."""

    async def test_normal_config_size_accepted(self, db, encryption_key):
        """Normal-sized configs are accepted."""
        # Create a reasonable config (~1KB)
        config = {
            "api_key": "sk_test_" + "x" * 100,
            "base_url": "https://api.example.com/v1",
            "webhook_secret": "whsec_" + "y" * 50,
            "options": {"timeout": 30, "retries": 3},
        }
        encrypted = encrypt_config(config, encryption_key)

        conn = Connection(
            provider_type="test",
            name="Normal Config",
            webhook_path="normal_config_test",
            config_encrypted=encrypted,
        )
        db.add(conn)
        await db.flush()  # Should succeed

        assert conn.id is not None

    async def test_large_config_rejected(self, db, encryption_key):
        """Config over 64KB is rejected."""
        await db.rollback()
        # Create config that's too large (> 64KB when encrypted)
        # 50KB of data → ~67KB encrypted (over 64KB limit)
        large_config = {"data": "x" * 50000}
        encrypted = encrypt_config(large_config, encryption_key)

        conn = Connection(
            provider_type="test",
            name="Large Config",
            webhook_path="large_config_test",
            config_encrypted=encrypted,
        )
        db.add(conn)

        with pytest.raises(IntegrityError):
            await db.flush()
