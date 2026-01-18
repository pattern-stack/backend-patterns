"""Tests for IntegrationMixin."""

from typing import ClassVar
from uuid import uuid4

import pytest

from pattern_stack.atoms.integrations import (
    Connection,
    IntegrationMixin,
    SyncStatus,
    encrypt_config,
    generate_key,
)
from pattern_stack.atoms.patterns import BasePattern, Field


# Test models defined at module level for SQLAlchemy
class MixinTestContact(BasePattern, IntegrationMixin):
    """Test contact model with IntegrationMixin."""

    __tablename__ = "mixin_test_contacts"
    __table_args__: ClassVar[dict] = {"extend_existing": True}

    name = Field(str, required=True, max_length=100)


class MixinTestDeal(BasePattern, IntegrationMixin):
    """Test deal model with IntegrationMixin."""

    __tablename__ = "mixin_test_deals"
    __table_args__: ClassVar[dict] = {"extend_existing": True}

    title = Field(str, required=True, max_length=200)


@pytest.fixture
def encryption_key() -> bytes:
    """Generate an encryption key for testing."""
    return generate_key()


@pytest.fixture
def sample_config(encryption_key: bytes) -> bytes:
    """Create sample encrypted config."""
    return encrypt_config({"api_key": "test_key"}, encryption_key)


class TestIntegrationMixinMarker:
    """Tests for IntegrationMixin as a marker."""

    def test_mixin_marker_property(self):
        """IntegrationMixin adds is_integration_enabled property."""
        contact = MixinTestContact(name="Test")
        assert contact.is_integration_enabled is True

    def test_model_without_mixin(self):
        """Model without mixin doesn't have is_integration_enabled."""

        class PlainModel(BasePattern):
            __tablename__ = "plain_model_no_mixin"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)

        plain = PlainModel(name="Test")
        assert not hasattr(plain, "is_integration_enabled")


@pytest.mark.asyncio
class TestIntegrationMixinMethods:
    """Tests for IntegrationMixin query methods."""

    @pytest.fixture
    async def test_connection(self, db, sample_config):
        """Create a test connection for sync records."""
        connection = Connection(
            provider_type="jira",
            name="Test Jira",
            webhook_path=f"test_jira_{uuid4().hex[:8]}",
            config_encrypted=sample_config,
        )
        db.add(connection)
        await db.flush()
        return connection

    async def test_get_sync_record_returns_none_when_not_synced(
        self, db, test_connection
    ):
        """get_sync_record returns None when entity has no sync record."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        sync_record = await contact.get_sync_record(db, test_connection.id)
        assert sync_record is None

    async def test_set_sync_record_creates_record(self, db, test_connection):
        """set_sync_record creates a new sync record."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        sync_record = await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        assert sync_record is not None
        assert sync_record.entity_type == "MixinTestContact"
        assert sync_record.entity_id == contact.id
        assert sync_record.connection_id == test_connection.id
        assert sync_record.external_id == "PROJ-123"
        assert sync_record.status == SyncStatus.PENDING.value

    async def test_set_sync_record_updates_existing(self, db, test_connection):
        """set_sync_record updates existing record."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        # Create initial sync record
        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        # Update to different external ID
        sync_record = await contact.set_sync_record(db, test_connection.id, "PROJ-456")
        await db.flush()

        assert sync_record.external_id == "PROJ-456"

        # Verify only one record exists for this connection
        retrieved = await contact.get_sync_record(db, test_connection.id)
        assert retrieved.external_id == "PROJ-456"

    async def test_set_sync_record_with_synced_status(self, db, test_connection):
        """set_sync_record with status='synced' sets synced_at."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        sync_record = await contact.set_sync_record(
            db, test_connection.id, "PROJ-123", status="synced"
        )
        await db.flush()

        assert sync_record.status == SyncStatus.SYNCED.value
        assert sync_record.synced_at is not None
        assert sync_record.error_count == 0

    async def test_get_sync_record_returns_existing(self, db, test_connection):
        """get_sync_record returns existing sync record."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        sync_record = await contact.get_sync_record(db, test_connection.id)
        assert sync_record is not None
        assert sync_record.external_id == "PROJ-123"

    async def test_get_sync_record_filters_by_connection(
        self, db, sample_config, test_connection
    ):
        """get_sync_record filters by connection_id."""
        # Create another connection
        other_connection = Connection(
            provider_type="salesforce",
            name="Test Salesforce",
            webhook_path=f"test_sf_{uuid4().hex[:8]}",
            config_encrypted=sample_config,
        )
        db.add(other_connection)
        await db.flush()

        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        # Create sync record for first connection
        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        # Should find for first connection
        found = await contact.get_sync_record(db, test_connection.id)
        assert found is not None
        assert found.external_id == "PROJ-123"

        # Should not find for other connection
        not_found = await contact.get_sync_record(db, other_connection.id)
        assert not_found is None

    async def test_mark_synced(self, db, test_connection):
        """mark_synced updates sync record to synced state."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        sync_record = await contact.mark_synced(db, test_connection.id)
        assert sync_record.status == SyncStatus.SYNCED.value
        assert sync_record.synced_at is not None
        assert sync_record.last_error is None
        assert sync_record.error_count == 0

    async def test_mark_synced_returns_none_without_record(self, db, test_connection):
        """mark_synced returns None if no sync record exists."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        result = await contact.mark_synced(db, test_connection.id)
        assert result is None

    async def test_mark_sync_error(self, db, test_connection):
        """mark_sync_error updates sync record to error state."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        sync_record = await contact.mark_sync_error(
            db, test_connection.id, "Connection timeout"
        )
        assert sync_record.status == SyncStatus.ERROR.value
        assert sync_record.last_error == "Connection timeout"
        assert sync_record.error_count == 1

    async def test_mark_sync_error_increments_count(self, db, test_connection):
        """mark_sync_error increments error count."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        await contact.mark_sync_error(db, test_connection.id, "Error 1")
        await contact.mark_sync_error(db, test_connection.id, "Error 2")
        sync_record = await contact.mark_sync_error(db, test_connection.id, "Error 3")

        assert sync_record.error_count == 3
        assert sync_record.last_error == "Error 3"

    async def test_clear_sync_record(self, db, test_connection):
        """clear_sync_record removes the sync record."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        result = await contact.clear_sync_record(db, test_connection.id)
        assert result is True

        # Verify record is gone
        sync_record = await contact.get_sync_record(db, test_connection.id)
        assert sync_record is None

    async def test_clear_sync_record_returns_false_when_no_record(
        self, db, test_connection
    ):
        """clear_sync_record returns False if no record exists."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        result = await contact.clear_sync_record(db, test_connection.id)
        assert result is False

    async def test_find_by_external_id(self, db, test_connection):
        """find_by_external_id returns entity by external ID."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        found = await MixinTestContact.find_by_external_id(
            db, test_connection.id, "PROJ-123"
        )
        assert found is not None
        assert found.id == contact.id
        assert found.name == "John Doe"

    async def test_find_by_external_id_returns_none_when_not_found(
        self, db, test_connection
    ):
        """find_by_external_id returns None when not found."""
        found = await MixinTestContact.find_by_external_id(
            db, test_connection.id, "NONEXISTENT"
        )
        assert found is None

    async def test_find_by_external_id_respects_entity_type(self, db, test_connection):
        """find_by_external_id only finds entities of the correct type."""
        contact = MixinTestContact(name="John Doe")
        deal = MixinTestDeal(title="Big Deal")
        db.add_all([contact, deal])
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        # Should find the contact
        found_contact = await MixinTestContact.find_by_external_id(
            db, test_connection.id, "PROJ-123"
        )
        assert found_contact is not None
        assert found_contact.id == contact.id

        # Should NOT find a deal with same external ID
        found_deal = await MixinTestDeal.find_by_external_id(
            db, test_connection.id, "PROJ-123"
        )
        assert found_deal is None

    async def test_set_sync_record_with_job_id(self, db, test_connection):
        """set_sync_record can track job ID for traceability."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        job_id = uuid4()
        sync_record = await contact.set_sync_record(
            db, test_connection.id, "PROJ-123", job_id=job_id
        )
        await db.flush()

        assert sync_record.last_job_id == job_id

    async def test_mark_synced_with_job_id(self, db, test_connection):
        """mark_synced can track job ID."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        job_id = uuid4()
        sync_record = await contact.mark_synced(db, test_connection.id, job_id=job_id)

        assert sync_record.last_job_id == job_id

    async def test_mark_sync_error_with_job_id(self, db, test_connection):
        """mark_sync_error can track job ID."""
        contact = MixinTestContact(name="John Doe")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, test_connection.id, "PROJ-123")
        await db.flush()

        job_id = uuid4()
        sync_record = await contact.mark_sync_error(
            db, test_connection.id, "Connection failed", job_id=job_id
        )

        assert sync_record.last_job_id == job_id


@pytest.mark.asyncio
class TestMultiConnectionScenarios:
    """Tests for multi-connection support in IntegrationMixin."""

    @pytest.fixture
    def encryption_key(self) -> bytes:
        """Generate an encryption key for testing."""
        return generate_key()

    @pytest.fixture
    def sample_config(self, encryption_key: bytes) -> bytes:
        """Create sample encrypted config."""
        return encrypt_config({"api_key": "test_key"}, encryption_key)

    @pytest.fixture
    async def linear_connections(self, db, sample_config):
        """Create multiple Linear connections (same provider type)."""
        conn1 = Connection(
            provider_type="linear",
            name="Engineering Linear",
            webhook_path=f"eng_linear_{uuid4().hex[:8]}",
            config_encrypted=sample_config,
        )
        conn2 = Connection(
            provider_type="linear",
            name="Design Linear",
            webhook_path=f"design_linear_{uuid4().hex[:8]}",
            config_encrypted=sample_config,
        )
        conn3 = Connection(
            provider_type="linear",
            name="Sales Linear",
            webhook_path=f"sales_linear_{uuid4().hex[:8]}",
            config_encrypted=sample_config,
        )
        db.add_all([conn1, conn2, conn3])
        await db.flush()
        return conn1, conn2, conn3

    async def test_entity_synced_to_multiple_connections(self, db, linear_connections):
        """Entity can have sync records for multiple connections."""
        conn1, conn2, conn3 = linear_connections

        contact = MixinTestContact(name="Multi-Sync Contact")
        db.add(contact)
        await db.flush()

        # Sync to all three connections
        await contact.set_sync_record(db, conn1.id, "ENG-123")
        await contact.set_sync_record(db, conn2.id, "DES-456")
        await contact.set_sync_record(db, conn3.id, "SALES-789")
        await db.flush()

        # Each connection should have its own sync record
        rec1 = await contact.get_sync_record(db, conn1.id)
        rec2 = await contact.get_sync_record(db, conn2.id)
        rec3 = await contact.get_sync_record(db, conn3.id)

        assert rec1.external_id == "ENG-123"
        assert rec2.external_id == "DES-456"
        assert rec3.external_id == "SALES-789"

    async def test_mark_synced_only_affects_specified_connection(
        self, db, linear_connections
    ):
        """mark_synced only updates the specified connection's sync record."""
        conn1, conn2, _conn3 = linear_connections

        contact = MixinTestContact(name="Multi-Sync Contact")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, conn1.id, "ENG-123")
        await contact.set_sync_record(db, conn2.id, "DES-456")
        await db.flush()

        # Mark only conn1 as synced
        await contact.mark_synced(db, conn1.id)
        await db.flush()

        rec1 = await contact.get_sync_record(db, conn1.id)
        rec2 = await contact.get_sync_record(db, conn2.id)

        assert rec1.status == SyncStatus.SYNCED.value
        assert rec1.synced_at is not None
        # conn2 should still be pending
        assert rec2.status == SyncStatus.PENDING.value
        assert rec2.synced_at is None

    async def test_mark_sync_error_only_affects_specified_connection(
        self, db, linear_connections
    ):
        """mark_sync_error only updates the specified connection's sync record."""
        conn1, conn2, _conn3 = linear_connections

        contact = MixinTestContact(name="Multi-Sync Contact")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, conn1.id, "ENG-123")
        await contact.set_sync_record(db, conn2.id, "DES-456")
        await db.flush()

        # Mark only conn2 as error
        await contact.mark_sync_error(db, conn2.id, "Connection failed")
        await db.flush()

        rec1 = await contact.get_sync_record(db, conn1.id)
        rec2 = await contact.get_sync_record(db, conn2.id)

        # conn1 should still be pending
        assert rec1.status == SyncStatus.PENDING.value
        assert rec1.last_error is None
        # conn2 should have error
        assert rec2.status == SyncStatus.ERROR.value
        assert rec2.last_error == "Connection failed"
        assert rec2.error_count == 1

    async def test_clear_sync_record_only_affects_specified_connection(
        self, db, linear_connections
    ):
        """clear_sync_record only removes the specified connection's sync record."""
        conn1, conn2, _conn3 = linear_connections

        contact = MixinTestContact(name="Multi-Sync Contact")
        db.add(contact)
        await db.flush()

        await contact.set_sync_record(db, conn1.id, "ENG-123")
        await contact.set_sync_record(db, conn2.id, "DES-456")
        await db.flush()

        # Clear only conn1's record
        result = await contact.clear_sync_record(db, conn1.id)
        await db.flush()

        assert result is True
        # conn1's record should be gone
        assert await contact.get_sync_record(db, conn1.id) is None
        # conn2's record should still exist
        rec2 = await contact.get_sync_record(db, conn2.id)
        assert rec2 is not None
        assert rec2.external_id == "DES-456"

    async def test_find_by_external_id_returns_correct_entity_per_connection(
        self, db, linear_connections
    ):
        """find_by_external_id correctly distinguishes between connections."""
        conn1, conn2, _conn3 = linear_connections

        contact1 = MixinTestContact(name="Contact One")
        contact2 = MixinTestContact(name="Contact Two")
        db.add_all([contact1, contact2])
        await db.flush()

        # Same external ID, different connections
        await contact1.set_sync_record(db, conn1.id, "PROJ-123")
        await contact2.set_sync_record(db, conn2.id, "PROJ-123")
        await db.flush()

        # Should find correct contact per connection
        found1 = await MixinTestContact.find_by_external_id(db, conn1.id, "PROJ-123")
        found2 = await MixinTestContact.find_by_external_id(db, conn2.id, "PROJ-123")

        assert found1.id == contact1.id
        assert found1.name == "Contact One"
        assert found2.id == contact2.id
        assert found2.name == "Contact Two"
