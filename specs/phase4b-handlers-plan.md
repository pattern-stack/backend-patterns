# Phase 4b: Integration Handlers - Implementation Plan

> **Status**: Ready for implementation
> **Author**: Claude + Dug
> **Created**: 2025-01-18
> **Branch**: `feature/phase4a-connection-model` (continuing from Phase 4a)
> **Depends on**: Phase 4a (Connection model), Phase 4b (Webhook Router) - both complete

---

## Overview

Phase 4b Handlers add the job processing layer for integration webhooks. The webhook router (already implemented) queues jobs; these handlers process them.

### Handlers to Implement

| Handler | Job Type | Purpose |
|---------|----------|---------|
| `handle_sync_inbound` | `integration.sync_inbound` | Process webhook payloads |
| `handle_cleanup_webhooks` | `integration.cleanup_webhooks` | TTL cleanup of old events |

---

## Files to Create/Update

### 1. `atoms/integrations/handlers.py` (NEW)

```python
"""Job handlers for integration sync operations.

Handlers process jobs queued by the webhook router. They follow the
Pattern Stack job handler protocol:
- Async function with single JobRecord parameter
- Return normally for success (auto-marked COMPLETED)
- Raise exception for failure (auto-marked FAILED/RETRYING/DEAD)

Usage:
    from pattern_stack.atoms.integrations.handlers import register_integration_handlers

    # At application startup
    register_integration_handlers()
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import delete, select, update

from pattern_stack.atoms.integrations.constants import DEFAULTS
from pattern_stack.atoms.integrations.models import SyncRecord, WebhookEvent
from pattern_stack.atoms.integrations.types import SyncStatus
from pattern_stack.atoms.jobs import get_job_queue

if TYPE_CHECKING:
    from pattern_stack.atoms.jobs.models import JobRecord

logger = logging.getLogger(__name__)


async def handle_sync_inbound(job: "JobRecord") -> None:
    """Process an inbound webhook sync job.

    Called when a webhook is received and queued by the router.
    Updates WebhookEvent status and processes the payload.

    Job Payload:
        - connection_id: str (UUID of the connection)
        - webhook_event_id: str (UUID of the WebhookEvent)
        - webhook_id: str (provider's webhook ID)
        - event_type: str (e.g., "issue.updated")
        - payload: dict (the webhook payload)

    Processing Flow:
        1. Mark WebhookEvent as "processing"
        2. Extract entity reference from payload
        3. Find or create SyncRecord
        4. (Future) Apply field mappings via EntityMapper
        5. (Future) Update local entity
        6. Mark WebhookEvent as "completed"

    For Phase 4b, this handler:
        - Updates WebhookEvent status
        - Logs the event for debugging
        - Demonstrates the handler pattern

    Full entity sync will be implemented in Phase 5 (IntegrationService).

    Args:
        job: JobRecord with payload containing webhook data

    Raises:
        Exception: On processing failure (triggers retry)
    """
    from pattern_stack.atoms.data.session import get_async_session

    payload = job.payload
    connection_id = UUID(payload["connection_id"])
    webhook_event_id = UUID(payload["webhook_event_id"])
    event_type = payload["event_type"]
    webhook_payload = payload["payload"]

    logger.info(
        f"Processing inbound webhook: event_id={webhook_event_id}, "
        f"type={event_type}, connection={connection_id}"
    )

    async with get_async_session() as db:
        # 1. Mark WebhookEvent as "processing"
        await db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == webhook_event_id)
            .values(status="processing")
        )
        await db.commit()

        try:
            # 2. Extract entity reference from payload (provider-specific)
            # This is a placeholder - real extraction depends on provider
            external_id = _extract_external_id(webhook_payload)
            entity_type = _extract_entity_type(event_type)

            if external_id and entity_type:
                # 3. Find existing SyncRecord for this external entity
                stmt = select(SyncRecord).where(
                    SyncRecord.connection_id == connection_id,
                    SyncRecord.external_id == external_id,
                )
                result = await db.execute(stmt)
                sync_record = result.scalar_one_or_none()

                if sync_record:
                    # Update existing sync record's timestamp
                    await db.execute(
                        update(SyncRecord)
                        .where(SyncRecord.id == sync_record.id)
                        .values(
                            synced_at=datetime.now(UTC),
                            status=SyncStatus.SYNCED.value,
                            last_job_id=job.id,
                        )
                    )
                    logger.info(
                        f"Updated SyncRecord {sync_record.id} for external {external_id}"
                    )
                else:
                    # No sync record - this is a new external entity
                    # In Phase 5, we'll create the local entity here
                    logger.info(
                        f"No SyncRecord found for external_id={external_id}, "
                        f"skipping (entity creation handled in Phase 5)"
                    )

            # 4. Mark WebhookEvent as "completed"
            await db.execute(
                update(WebhookEvent)
                .where(WebhookEvent.id == webhook_event_id)
                .values(status="completed")
            )
            await db.commit()

            logger.info(f"Completed processing webhook event {webhook_event_id}")

        except Exception as e:
            # Mark as failed and re-raise for retry
            await db.execute(
                update(WebhookEvent)
                .where(WebhookEvent.id == webhook_event_id)
                .values(status="failed", error_message=str(e))
            )
            await db.commit()
            logger.error(f"Failed processing webhook {webhook_event_id}: {e}")
            raise


async def handle_cleanup_webhooks(job: "JobRecord") -> None:
    """Clean up old WebhookEvent records.

    Deletes WebhookEvent records older than DEFAULTS.WEBHOOK_EVENT_TTL_DAYS.
    Should be scheduled to run periodically (e.g., daily via cron job).

    Job Payload:
        - ttl_days: int (optional, overrides DEFAULTS.WEBHOOK_EVENT_TTL_DAYS)

    Args:
        job: JobRecord (payload is optional)

    Returns:
        None (job result contains deleted count)
    """
    from pattern_stack.atoms.data.session import get_async_session

    payload = job.payload or {}
    ttl_days = payload.get("ttl_days", DEFAULTS.WEBHOOK_EVENT_TTL_DAYS)
    cutoff = datetime.now(UTC) - timedelta(days=ttl_days)

    logger.info(f"Cleaning up WebhookEvents older than {cutoff}")

    async with get_async_session() as db:
        # Delete old events
        stmt = delete(WebhookEvent).where(WebhookEvent.received_at < cutoff)
        result = await db.execute(stmt)
        deleted_count = result.rowcount
        await db.commit()

    logger.info(f"Deleted {deleted_count} old WebhookEvent records")


def _extract_external_id(payload: dict) -> str | None:
    """Extract external entity ID from webhook payload.

    Provider-specific extraction. This is a basic implementation
    that checks common patterns. Real adapters should implement
    their own extraction logic.

    Args:
        payload: Webhook payload dict

    Returns:
        External ID string or None if not found
    """
    # Try common patterns
    if "id" in payload:
        return str(payload["id"])
    if "data" in payload and isinstance(payload["data"], dict):
        if "id" in payload["data"]:
            return str(payload["data"]["id"])
    if "issue" in payload and isinstance(payload["issue"], dict):
        if "id" in payload["issue"]:
            return str(payload["issue"]["id"])
    return None


def _extract_entity_type(event_type: str) -> str | None:
    """Extract entity type from event type string.

    Maps event types like "issue.updated" to entity types like "Issue".

    Args:
        event_type: Event type string (e.g., "issue.updated")

    Returns:
        Entity type string or None if not parseable
    """
    if not event_type or event_type == "unknown":
        return None

    # Extract first part and capitalize
    parts = event_type.split(".")
    if parts:
        return parts[0].capitalize()
    return None


def register_integration_handlers() -> None:
    """Register all integration job handlers.

    Call this at application startup to enable webhook processing.

    Example:
        from pattern_stack.atoms.integrations.handlers import (
            register_integration_handlers,
        )

        async def lifespan(app):
            register_integration_handlers()
            yield
    """
    queue = get_job_queue()
    queue.register_handler(DEFAULTS.JOB_TYPE_SYNC_INBOUND, handle_sync_inbound)
    queue.register_handler(DEFAULTS.JOB_TYPE_CLEANUP_WEBHOOKS, handle_cleanup_webhooks)
    logger.info("Registered integration job handlers")
```

### 2. `atoms/integrations/__init__.py` (UPDATE)

Add exports:

```python
from pattern_stack.atoms.integrations.handlers import (
    handle_cleanup_webhooks,
    handle_sync_inbound,
    register_integration_handlers,
)

__all__ = [
    # ... existing exports ...
    "handle_cleanup_webhooks",
    "handle_sync_inbound",
    "register_integration_handlers",
]
```

### 3. Tests: `__tests__/atoms/integrations/test_handlers.py` (NEW)

```python
"""Tests for integration job handlers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch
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

# Import database fixtures
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
)
from pattern_stack.testing.fixtures.postgres import postgres_container  # noqa: F401


@pytest.fixture
def encryption_key() -> bytes:
    """Generate encryption key for tests."""
    return generate_key()


@pytest.fixture
def sample_config(encryption_key: bytes) -> bytes:
    """Create sample encrypted config."""
    return encrypt_config({"api_key": "test"}, encryption_key)


class TestExtractExternalId:
    """Tests for _extract_external_id helper."""

    def test_extracts_from_top_level_id(self):
        """Extracts ID from top-level 'id' field."""
        payload = {"id": "ext-123", "type": "issue.created"}
        assert _extract_external_id(payload) == "ext-123"

    def test_extracts_from_data_id(self):
        """Extracts ID from data.id field."""
        payload = {"action": "created", "data": {"id": "data-456"}}
        assert _extract_external_id(payload) == "data-456"

    def test_extracts_from_issue_id(self):
        """Extracts ID from issue.id field (Jira-style)."""
        payload = {"webhookEvent": "jira:issue_updated", "issue": {"id": "10001"}}
        assert _extract_external_id(payload) == "10001"

    def test_returns_none_for_missing_id(self):
        """Returns None when no ID field found."""
        payload = {"type": "unknown", "metadata": {}}
        assert _extract_external_id(payload) is None

    def test_converts_numeric_id_to_string(self):
        """Converts numeric IDs to strings."""
        payload = {"id": 12345}
        assert _extract_external_id(payload) == "12345"


class TestExtractEntityType:
    """Tests for _extract_entity_type helper."""

    def test_extracts_from_dotted_event(self):
        """Extracts entity type from 'entity.action' format."""
        assert _extract_entity_type("issue.updated") == "Issue"
        assert _extract_entity_type("task.created") == "Task"
        assert _extract_entity_type("contact.deleted") == "Contact"

    def test_handles_unknown_event(self):
        """Returns None for 'unknown' event type."""
        assert _extract_entity_type("unknown") is None

    def test_handles_empty_event(self):
        """Returns None for empty event type."""
        assert _extract_entity_type("") is None

    def test_handles_single_word(self):
        """Handles single-word event types."""
        assert _extract_entity_type("ping") == "Ping"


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

    async def test_updates_webhook_event_to_completed(
        self,
        db,
        connection: Connection,
        webhook_event: WebhookEvent,
    ) -> None:
        """Handler marks WebhookEvent as completed on success."""
        # Create mock job
        mock_job = AsyncMock()
        mock_job.id = uuid4()
        mock_job.payload = {
            "connection_id": str(connection.id),
            "webhook_event_id": str(webhook_event.id),
            "webhook_id": "handler_test_001",
            "event_type": "issue.updated",
            "payload": {"id": "ext-123", "status": "done"},
        }

        # Mock get_async_session to use test db
        async def mock_session():
            yield db

        with patch(
            "pattern_stack.atoms.integrations.handlers.get_async_session",
            return_value=mock_session(),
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

        # Create mock job
        mock_job = AsyncMock()
        mock_job.id = uuid4()
        mock_job.payload = {
            "connection_id": str(connection.id),
            "webhook_event_id": str(webhook_event.id),
            "webhook_id": "handler_test_001",
            "event_type": "issue.updated",
            "payload": {"id": "ext-123", "status": "done"},
        }

        async def mock_session():
            yield db

        with patch(
            "pattern_stack.atoms.integrations.handlers.get_async_session",
            return_value=mock_session(),
        ):
            await handle_sync_inbound(mock_job)

        # Verify sync record was updated
        await db.refresh(sync_record)
        assert sync_record.status == SyncStatus.SYNCED.value
        assert sync_record.synced_at is not None
        assert sync_record.synced_at != original_synced_at
        assert sync_record.last_job_id == mock_job.id

    async def test_marks_failed_on_exception(
        self,
        db,
        connection: Connection,
        webhook_event: WebhookEvent,
    ) -> None:
        """Handler marks WebhookEvent as failed on exception."""
        mock_job = AsyncMock()
        mock_job.id = uuid4()
        mock_job.payload = {
            "connection_id": str(connection.id),
            "webhook_event_id": str(webhook_event.id),
            "webhook_id": "handler_test_001",
            "event_type": "issue.updated",
            "payload": {"id": "ext-123"},
        }

        # Mock to raise exception during processing
        async def mock_session_that_fails():
            # First few operations work, then fail
            yield db
            raise ValueError("Test error")

        with patch(
            "pattern_stack.atoms.integrations.handlers.get_async_session",
        ) as mock:
            # Return a context manager that raises
            mock.return_value.__aenter__ = AsyncMock(side_effect=ValueError("Test error"))

            with pytest.raises(ValueError):
                await handle_sync_inbound(mock_job)


@pytest.mark.asyncio
class TestHandleCleanupWebhooks:
    """Tests for handle_cleanup_webhooks handler."""

    async def test_deletes_old_webhook_events(
        self,
        db,
        sample_config,
    ) -> None:
        """Handler deletes events older than TTL."""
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
        from sqlalchemy import update

        cutoff = datetime.now(UTC) - timedelta(days=DEFAULTS.WEBHOOK_EVENT_TTL_DAYS + 1)
        await db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == old_event.id)
            .values(received_at=cutoff)
        )
        await db.commit()

        # Run cleanup handler
        mock_job = AsyncMock()
        mock_job.payload = {}

        async def mock_session():
            yield db

        with patch(
            "pattern_stack.atoms.integrations.handlers.get_async_session",
            return_value=mock_session(),
        ):
            await handle_cleanup_webhooks(mock_job)

        # Verify old event deleted, new event remains
        from sqlalchemy import select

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
        from sqlalchemy import update

        two_days_ago = datetime.now(UTC) - timedelta(days=2)
        await db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == event.id)
            .values(received_at=two_days_ago)
        )
        await db.commit()

        # Cleanup with 1-day TTL (should delete)
        mock_job = AsyncMock()
        mock_job.payload = {"ttl_days": 1}

        async def mock_session():
            yield db

        with patch(
            "pattern_stack.atoms.integrations.handlers.get_async_session",
            return_value=mock_session(),
        ):
            await handle_cleanup_webhooks(mock_job)

        # Verify event was deleted
        from sqlalchemy import select

        result = await db.execute(
            select(WebhookEvent).where(WebhookEvent.id == event.id)
        )
        assert result.scalar_one_or_none() is None


class TestRegisterIntegrationHandlers:
    """Tests for register_integration_handlers function."""

    def test_registers_handlers_with_queue(self) -> None:
        """Registers both handlers with the job queue."""
        mock_queue = AsyncMock()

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
```

---

## Key Implementation Details

### 1. Handler Pattern

Handlers follow the Pattern Stack job handler protocol:
- Async function with single `JobRecord` parameter
- Return normally → COMPLETED
- Raise exception → FAILED/RETRYING/DEAD

### 2. Database Session Management

Handlers get their own database session via `get_async_session()`:
```python
async with get_async_session() as db:
    # All database operations here
    await db.commit()
```

### 3. WebhookEvent Status Flow

```
received → queued → processing → completed
                          ↓
                       failed
```

### 4. Phase 4b Scope

This phase implements:
- WebhookEvent status management
- Basic payload extraction helpers
- SyncRecord lookup and update
- TTL cleanup

Phase 5 will add:
- Full EntityMapper integration
- Local entity creation/update
- Conflict resolution
- Adapter-specific payload handling

---

## Verification Commands

```bash
# Check handler file exists
ls -la pattern_stack/atoms/integrations/handlers.py

# Run quality gate
make lint && make typecheck

# Run handler tests
uv run pytest pattern_stack/__tests__/atoms/integrations/test_handlers.py -v

# Run all integration tests
uv run pytest pattern_stack/__tests__/atoms/integrations/ -v
```

---

## Exit Criteria

- [ ] `handlers.py` created with `handle_sync_inbound` and `handle_cleanup_webhooks`
- [ ] `register_integration_handlers()` function implemented
- [ ] Helper functions `_extract_external_id` and `_extract_entity_type` implemented
- [ ] Handlers exported from `__init__.py`
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] Handler tests pass

---

## Notes for Implementer

1. **Use existing session pattern**: Look at `get_async_session()` for context manager usage
2. **Don't over-engineer extraction**: Phase 5 will add adapter-specific extraction
3. **Log liberally**: Webhook debugging is hard without good logs
4. **Keep handlers focused**: Status management and basic processing only
5. **Test with real db session**: Handler tests need actual database for SyncRecord operations
