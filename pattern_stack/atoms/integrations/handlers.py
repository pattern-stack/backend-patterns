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
import os
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import delete, select, update

from pattern_stack.atoms.integrations.constants import DEFAULTS
from pattern_stack.atoms.integrations.models import SyncRecord, WebhookEvent
from pattern_stack.atoms.integrations.types import SyncStatus, WebhookEventStatus
from pattern_stack.atoms.jobs import get_job_queue

if TYPE_CHECKING:
    from pattern_stack.atoms.jobs.models import JobRecord

logger = logging.getLogger(__name__)


def _get_database_url() -> str:
    """Get database URL from environment.

    Returns:
        Database URL string

    Raises:
        ValueError: If DATABASE_URL is not set
    """
    url = os.getenv("DATABASE_URL")
    if not url:
        raise ValueError(
            "DATABASE_URL environment variable must be set for job handlers"
        )
    return url


async def handle_sync_inbound(job: JobRecord) -> None:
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
    from typing import cast

    from pattern_stack.atoms.data.session import get_session_manager

    # Cast payload to dict - JobRecord.payload is typed as JSON column
    job_payload = cast("dict[str, Any]", job.payload)
    connection_id = UUID(str(job_payload["connection_id"]))
    webhook_event_id = UUID(str(job_payload["webhook_event_id"]))
    event_type = str(job_payload["event_type"])
    webhook_payload = cast("dict[str, Any]", job_payload["payload"])

    logger.info(
        f"Processing inbound webhook: event_id={webhook_event_id}, "
        f"type={event_type}, connection={connection_id}"
    )

    session_manager = get_session_manager(_get_database_url())
    async with session_manager.get_session() as db:
        # 1. Mark WebhookEvent as "processing"
        await db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == webhook_event_id)
            .values(status=WebhookEventStatus.PROCESSING.value)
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
                .values(status=WebhookEventStatus.COMPLETED.value)
            )
            await db.commit()

            logger.info(f"Completed processing webhook event {webhook_event_id}")

            # TODO(Phase 5): Add metrics hook for observability
            # metrics.increment("webhooks.processed", tags={"type": event_type})

        except Exception as e:
            # Mark as failed and re-raise for retry
            await db.execute(
                update(WebhookEvent)
                .where(WebhookEvent.id == webhook_event_id)
                .values(status=WebhookEventStatus.FAILED.value, error_message=str(e))
            )
            await db.commit()
            logger.error(f"Failed processing webhook {webhook_event_id}: {e}")

            # TODO(Phase 5): Add metrics hook for failed webhooks
            # metrics.increment("webhooks.failed", tags={"type": event_type})

            raise


async def handle_cleanup_webhooks(job: JobRecord) -> None:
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
    from typing import cast

    from pattern_stack.atoms.data.session import get_session_manager

    # Cast payload to dict - JobRecord.payload is typed as JSON column
    job_payload = cast("dict[str, Any]", job.payload) if job.payload else {}
    ttl_days: int = job_payload.get("ttl_days", DEFAULTS.WEBHOOK_EVENT_TTL_DAYS)
    cutoff = datetime.now(UTC) - timedelta(days=ttl_days)

    logger.info(f"Cleaning up WebhookEvents older than {cutoff}")

    session_manager = get_session_manager(_get_database_url())
    async with session_manager.get_session() as db:
        # Delete old events
        stmt = delete(WebhookEvent).where(WebhookEvent.received_at < cutoff)
        result = await db.execute(stmt)
        deleted_count = result.rowcount
        await db.commit()

    logger.info(f"Deleted {deleted_count} old WebhookEvent records")

    # TODO(Phase 5): Add metrics hook for cleanup operations
    # metrics.gauge("webhooks.cleaned_up", deleted_count)


def _extract_external_id(payload: dict[str, Any]) -> str | None:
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
    if (
        "data" in payload
        and isinstance(payload["data"], dict)
        and "id" in payload["data"]
    ):
        return str(payload["data"]["id"])
    if (
        "issue" in payload
        and isinstance(payload["issue"], dict)
        and "id" in payload["issue"]
    ):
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
