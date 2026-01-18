"""Tests for integration job handlers.

Tests for:
- _extract_external_id helper
- _extract_entity_type helper
- handle_sync_inbound handler
- handle_cleanup_webhooks handler
- register_integration_handlers
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from pattern_stack.atoms.integrations.constants import DEFAULTS
from pattern_stack.atoms.integrations.encryption import encrypt_config, generate_key
from pattern_stack.atoms.integrations.handlers import (
    _extract_entity_type,
    _extract_external_id,
    handle_cleanup_webhooks,
    handle_sync_inbound,
    register_integration_handlers,
)
from pattern_stack.atoms.integrations.models import Connection, SyncRecord, WebhookEvent
from pattern_stack.atoms.integrations.types import SyncStatus


@pytest.fixture
def encryption_key() -> bytes:
    """Generate encryption key for tests."""
    return generate_key()


@pytest.fixture
def sample_config(encryption_key: bytes) -> bytes:
    """Create sample encrypted config."""
    return encrypt_config({"api_key": "test"}, encryption_key)


def _create_mock_session_manager(db):
    """Create a mock session manager that yields the test db session."""
    mock_manager = MagicMock()

    @asynccontextmanager
    async def mock_get_session():
        yield db

    mock_manager.get_session = mock_get_session
    return mock_manager


class TestExtractExternalId:
    """Tests for _extract_external_id helper."""

    def test_extracts_from_top_level_id(self) -> None:
        """Extracts ID from top-level 'id' field."""
        payload = {"id": "ext-123", "type": "issue.created"}
        assert _extract_external_id(payload) == "ext-123"

    def test_extracts_from_data_id(self) -> None:
        """Extracts ID from data.id field."""
        payload = {"action": "created", "data": {"id": "data-456"}}
        assert _extract_external_id(payload) == "data-456"

    def test_extracts_from_issue_id(self) -> None:
        """Extracts ID from issue.id field (Jira-style)."""
        payload = {"webhookEvent": "jira:issue_updated", "issue": {"id": "10001"}}
        assert _extract_external_id(payload) == "10001"

    def test_returns_none_for_missing_id(self) -> None:
        """Returns None when no ID field found."""
        payload = {"type": "unknown", "metadata": {}}
        assert _extract_external_id(payload) is None

    def test_converts_numeric_id_to_string(self) -> None:
        """Converts numeric IDs to strings."""
        payload = {"id": 12345}
        assert _extract_external_id(payload) == "12345"

    def test_handles_empty_payload(self) -> None:
        """Handles empty payload gracefully."""
        payload: dict = {}
        assert _extract_external_id(payload) is None

    def test_prefers_top_level_over_nested(self) -> None:
        """Prefers top-level id over nested data.id."""
        payload = {"id": "top-level", "data": {"id": "nested"}}
        assert _extract_external_id(payload) == "top-level"


class TestExtractEntityType:
    """Tests for _extract_entity_type helper."""

    def test_extracts_from_dotted_event(self) -> None:
        """Extracts entity type from 'entity.action' format."""
        assert _extract_entity_type("issue.updated") == "Issue"
        assert _extract_entity_type("task.created") == "Task"
        assert _extract_entity_type("contact.deleted") == "Contact"

    def test_handles_unknown_event(self) -> None:
        """Returns None for 'unknown' event type."""
        assert _extract_entity_type("unknown") is None

    def test_handles_empty_event(self) -> None:
        """Returns None for empty event type."""
        assert _extract_entity_type("") is None

    def test_handles_single_word(self) -> None:
        """Handles single-word event types."""
        assert _extract_entity_type("ping") == "Ping"

    def test_handles_multiple_dots(self) -> None:
        """Handles event types with multiple dots."""
        assert _extract_entity_type("jira.issue.updated") == "Jira"

    def test_handles_lowercase_conversion(self) -> None:
        """Capitalizes lowercase entity types."""
        assert _extract_entity_type("ISSUE.UPDATED") == "Issue"


@pytest.mark.asyncio
class TestHandleSyncInbound:
    """Tests for handle_sync_inbound handler."""

    @pytest.fixture
    async def connection(self, db, sample_config) -> Connection:
        """Create test connection."""
        conn = Connection(
            provider_type="test",
            name="Test Connection",
            webhook_path="test_handler",
            config_encrypted=sample_config,
        )
        db.add(conn)
        await db.flush()
        return conn

    @pytest.fixture
    async def webhook_event(self, db, connection: Connection) -> WebhookEvent:
        """Create test webhook event."""
        event = WebhookEvent(
            connection_id=connection.id,
            webhook_id="handler_test_001",
            event_type="issue.updated",
            status="queued",
        )
        db.add(event)
        await db.flush()
        return event

    def _create_mock_job(
        self,
        connection_id: str,
        webhook_event_id: str,
        payload: dict | None = None,
    ) -> MagicMock:
        """Create a mock job with the expected structure."""
        mock_job = MagicMock()
        mock_job.id = uuid4()
        mock_job.payload = {
            "connection_id": connection_id,
            "webhook_event_id": webhook_event_id,
            "webhook_id": "handler_test_001",
            "event_type": "issue.updated",
            "payload": payload or {"id": "ext-123", "status": "done"},
        }
        return mock_job

    async def test_updates_webhook_event_to_completed(
        self,
        db,
        connection: Connection,
        webhook_event: WebhookEvent,
    ) -> None:
        """Handler marks WebhookEvent as completed on success."""
        mock_job = self._create_mock_job(
            str(connection.id),
            str(webhook_event.id),
        )

        mock_manager = _create_mock_session_manager(db)

        # Patch the get_session_manager at the data.session module level
        # since that's where it's imported from
        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                await handle_sync_inbound(mock_job)

        # Refresh and verify
        await db.refresh(webhook_event)
        assert webhook_event.status == "completed"

    async def test_updates_existing_sync_record(
        self,
        db,
        connection: Connection,
        webhook_event: WebhookEvent,
    ) -> None:
        """Handler updates existing SyncRecord when found."""
        # Create existing sync record
        sync_record = SyncRecord(
            entity_type="Issue",
            entity_id=uuid4(),
            connection_id=connection.id,
            external_id="ext-123",
            status=SyncStatus.PENDING.value,
        )
        db.add(sync_record)
        await db.flush()
        original_synced_at = sync_record.synced_at

        mock_job = self._create_mock_job(
            str(connection.id),
            str(webhook_event.id),
        )

        mock_manager = _create_mock_session_manager(db)

        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                await handle_sync_inbound(mock_job)

        # Verify sync record was updated
        await db.refresh(sync_record)
        assert sync_record.status == SyncStatus.SYNCED.value
        assert sync_record.synced_at is not None
        assert sync_record.synced_at != original_synced_at
        assert sync_record.last_job_id == mock_job.id

    async def test_handles_missing_external_id(
        self,
        db,
        connection: Connection,
        webhook_event: WebhookEvent,
    ) -> None:
        """Handler completes even when no external ID found in payload."""
        mock_job = self._create_mock_job(
            str(connection.id),
            str(webhook_event.id),
            payload={"type": "test", "metadata": {}},  # No id field
        )

        mock_manager = _create_mock_session_manager(db)

        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                await handle_sync_inbound(mock_job)

        # Should still complete successfully
        await db.refresh(webhook_event)
        assert webhook_event.status == "completed"

    async def test_handles_no_matching_sync_record(
        self,
        db,
        connection: Connection,
        webhook_event: WebhookEvent,
    ) -> None:
        """Handler completes when no matching SyncRecord exists."""
        mock_job = self._create_mock_job(
            str(connection.id),
            str(webhook_event.id),
            payload={"id": "nonexistent-123"},  # ID that has no sync record
        )

        mock_manager = _create_mock_session_manager(db)

        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                await handle_sync_inbound(mock_job)

        # Should complete successfully, just log that no sync record found
        await db.refresh(webhook_event)
        assert webhook_event.status == "completed"

    async def test_marks_failed_on_exception(
        self,
        db,
        connection: Connection,
        webhook_event: WebhookEvent,
    ) -> None:
        """Handler marks WebhookEvent as failed on exception and re-raises."""
        mock_job = self._create_mock_job(
            str(connection.id),
            str(webhook_event.id),
        )

        mock_manager = _create_mock_session_manager(db)

        # Patch the select statement to raise after first use
        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                with patch(
                    "pattern_stack.atoms.integrations.handlers.select",
                    side_effect=ValueError("Test error"),
                ):
                    with pytest.raises(ValueError, match="Test error"):
                        await handle_sync_inbound(mock_job)

        # Verify event was marked as failed
        await db.refresh(webhook_event)
        assert webhook_event.status == "failed"
        assert webhook_event.error_message == "Test error"


@pytest.mark.asyncio
class TestHandleCleanupWebhooks:
    """Tests for handle_cleanup_webhooks handler."""

    async def test_deletes_old_webhook_events(
        self,
        db,
        sample_config,
    ) -> None:
        """Handler deletes events older than TTL."""
        from sqlalchemy import select, update

        # Create a connection first
        conn = Connection(
            provider_type="test",
            name="Cleanup Test",
            webhook_path="cleanup_test",
            config_encrypted=sample_config,
        )
        db.add(conn)
        await db.flush()

        # Create old and new events
        old_event = WebhookEvent(
            connection_id=conn.id,
            webhook_id="old_001",
            event_type="test",
            status="completed",
        )
        new_event = WebhookEvent(
            connection_id=conn.id,
            webhook_id="new_001",
            event_type="test",
            status="completed",
        )
        db.add_all([old_event, new_event])
        await db.flush()

        # Manually set old_event received_at to past
        cutoff = datetime.now(UTC) - timedelta(days=DEFAULTS.WEBHOOK_EVENT_TTL_DAYS + 1)
        await db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == old_event.id)
            .values(received_at=cutoff)
        )
        await db.commit()

        # Run cleanup handler
        mock_job = MagicMock()
        mock_job.payload = {}

        mock_manager = _create_mock_session_manager(db)

        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                await handle_cleanup_webhooks(mock_job)

        # Verify old event deleted, new event remains
        result = await db.execute(
            select(WebhookEvent).where(WebhookEvent.connection_id == conn.id)
        )
        remaining = result.scalars().all()
        assert len(remaining) == 1
        assert remaining[0].webhook_id == "new_001"

    async def test_respects_custom_ttl(
        self,
        db,
        sample_config,
    ) -> None:
        """Handler respects custom TTL from payload."""
        from sqlalchemy import select, update

        conn = Connection(
            provider_type="test",
            name="Custom TTL Test",
            webhook_path="custom_ttl_test",
            config_encrypted=sample_config,
        )
        db.add(conn)
        await db.flush()

        event = WebhookEvent(
            connection_id=conn.id,
            webhook_id="ttl_001",
            event_type="test",
            status="completed",
        )
        db.add(event)
        await db.flush()

        # Set event to 2 days old
        two_days_ago = datetime.now(UTC) - timedelta(days=2)
        await db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == event.id)
            .values(received_at=two_days_ago)
        )
        await db.commit()

        # Cleanup with 1-day TTL (should delete)
        mock_job = MagicMock()
        mock_job.payload = {"ttl_days": 1}

        mock_manager = _create_mock_session_manager(db)

        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                await handle_cleanup_webhooks(mock_job)

        # Verify event was deleted
        result = await db.execute(
            select(WebhookEvent).where(WebhookEvent.id == event.id)
        )
        assert result.scalar_one_or_none() is None

    async def test_keeps_recent_events(
        self,
        db,
        sample_config,
    ) -> None:
        """Handler keeps events within TTL period."""
        from sqlalchemy import select

        conn = Connection(
            provider_type="test",
            name="Keep Recent Test",
            webhook_path="keep_recent_test",
            config_encrypted=sample_config,
        )
        db.add(conn)
        await db.flush()

        # Create a recent event (within TTL)
        recent_event = WebhookEvent(
            connection_id=conn.id,
            webhook_id="recent_001",
            event_type="test",
            status="completed",
        )
        db.add(recent_event)
        await db.flush()

        # Run cleanup with default TTL
        mock_job = MagicMock()
        mock_job.payload = {}

        mock_manager = _create_mock_session_manager(db)

        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                await handle_cleanup_webhooks(mock_job)

        # Verify recent event still exists
        result = await db.execute(
            select(WebhookEvent).where(WebhookEvent.id == recent_event.id)
        )
        assert result.scalar_one_or_none() is not None

    async def test_handles_none_payload(
        self,
        db,
        sample_config,
    ) -> None:
        """Handler handles None payload gracefully."""
        # Create a connection and event
        conn = Connection(
            provider_type="test",
            name="None Payload Test",
            webhook_path="none_payload_test",
            config_encrypted=sample_config,
        )
        db.add(conn)
        await db.flush()

        # Run cleanup with None payload
        mock_job = MagicMock()
        mock_job.payload = None

        mock_manager = _create_mock_session_manager(db)

        with patch(
            "pattern_stack.atoms.integrations.handlers._get_database_url",
            return_value="test://db",
        ):
            with patch(
                "pattern_stack.atoms.data.session.get_session_manager",
                return_value=mock_manager,
            ):
                # Should not raise
                await handle_cleanup_webhooks(mock_job)


class TestRegisterIntegrationHandlers:
    """Tests for register_integration_handlers function."""

    def test_registers_handlers_with_queue(self) -> None:
        """Registers both handlers with the job queue."""
        mock_queue = MagicMock()

        with patch(
            "pattern_stack.atoms.integrations.handlers.get_job_queue",
            return_value=mock_queue,
        ):
            register_integration_handlers()

        # Verify both handlers registered
        assert mock_queue.register_handler.call_count == 2

        call_args = [call[0] for call in mock_queue.register_handler.call_args_list]
        job_types = [args[0] for args in call_args]

        assert DEFAULTS.JOB_TYPE_SYNC_INBOUND in job_types
        assert DEFAULTS.JOB_TYPE_CLEANUP_WEBHOOKS in job_types

    def test_registers_correct_handler_functions(self) -> None:
        """Verifies the correct handler functions are registered."""
        mock_queue = MagicMock()

        with patch(
            "pattern_stack.atoms.integrations.handlers.get_job_queue",
            return_value=mock_queue,
        ):
            register_integration_handlers()

        # Get the handlers that were registered
        calls = mock_queue.register_handler.call_args_list
        handlers_by_type = {call[0][0]: call[0][1] for call in calls}

        # Verify correct handlers are registered
        assert handlers_by_type[DEFAULTS.JOB_TYPE_SYNC_INBOUND] == handle_sync_inbound
        assert (
            handlers_by_type[DEFAULTS.JOB_TYPE_CLEANUP_WEBHOOKS]
            == handle_cleanup_webhooks
        )

    def test_can_be_called_multiple_times(self) -> None:
        """Can be called multiple times without error."""
        mock_queue = MagicMock()

        with patch(
            "pattern_stack.atoms.integrations.handlers.get_job_queue",
            return_value=mock_queue,
        ):
            register_integration_handlers()
            register_integration_handlers()

        # Should have been called 4 times total (2 handlers x 2 calls)
        assert mock_queue.register_handler.call_count == 4
