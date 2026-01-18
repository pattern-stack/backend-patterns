"""Webhook router for receiving external provider webhooks.

Provides a connection-aware webhook endpoint that:
1. Validates webhook signatures
2. Deduplicates using WebhookEvent table
3. Queues jobs for async processing

Usage:
    from pattern_stack.atoms.integrations.router import create_webhook_router
    from pattern_stack.atoms.integrations import get_integration_registry

    router = create_webhook_router(
        registry=get_integration_registry(),
        encryption_key=settings.ENCRYPTION_KEY,
    )
    app.include_router(router, prefix="/webhooks")
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import AsyncGenerator, Callable
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import get_db
from pattern_stack.atoms.integrations.constants import DEFAULTS
from pattern_stack.atoms.integrations.models import WebhookEvent
from pattern_stack.atoms.jobs import get_job_queue

if TYPE_CHECKING:
    from pattern_stack.atoms.integrations.registry import IntegrationRegistry

logger = logging.getLogger(__name__)

DbDependency = Callable[..., AsyncGenerator[AsyncSession, None]]


def create_webhook_router(
    registry: IntegrationRegistry,
    encryption_key: bytes,
    db_dependency: DbDependency | None = None,
) -> APIRouter:
    """Create webhook router for all connections.

    Creates endpoint: POST /connections/{webhook_path}

    Args:
        registry: Integration registry with connections
        encryption_key: Key for decrypting connection configs
        db_dependency: Optional custom database session dependency

    Returns:
        Configured FastAPI router

    Example:
        router = create_webhook_router(registry, encryption_key)
        app.include_router(router, prefix="/webhooks")
        # Endpoint: POST /webhooks/connections/{webhook_path}
    """
    _get_db = db_dependency if db_dependency is not None else get_db
    _registry = registry
    _encryption_key = encryption_key

    router = APIRouter(tags=["webhooks"])

    @router.post(
        "/connections/{webhook_path}",
        status_code=status.HTTP_200_OK,
        response_model=dict[str, Any],
    )
    async def receive_webhook(
        webhook_path: str,
        request: Request,
        db: AsyncSession = Depends(_get_db),
        x_signature: str | None = Header(None, alias="X-Signature"),
        x_hub_signature: str | None = Header(None, alias="X-Hub-Signature-256"),
    ) -> dict[str, Any]:
        """Receive and process a webhook from an external provider.

        This endpoint:
        1. Looks up the connection by webhook_path
        2. Validates the webhook signature
        3. Checks for duplicate delivery (idempotency)
        4. Queues a job for async processing
        5. Returns 200 OK

        Always returns 200 to prevent provider retries. Errors are logged internally.

        Args:
            webhook_path: The connection's webhook path slug
            request: The incoming request
            db: Database session
            x_signature: Signature header (provider-specific)
            x_hub_signature: GitHub-style signature header

        Returns:
            {"status": "ok"} on success
            {"status": "duplicate"} if already processed
        """
        # Get raw body for signature validation
        body = await request.body()

        # 1. Look up connection
        connection = _registry.get_connection_by_webhook_path(webhook_path)
        if connection is None:
            logger.warning(f"Webhook received for unknown path: {webhook_path}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found",
            )

        if not connection.enabled:
            logger.warning(f"Webhook received for disabled connection: {connection.id}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Connection is disabled",
            )

        # 2. Get adapter and validate signature
        try:
            adapter = _registry.get_adapter_for_connection(
                connection.id, _encryption_key
            )
        except Exception as e:
            logger.error(f"Failed to get adapter for connection {connection.id}: {e}")
            # Return 200 to prevent retries - log error internally
            return {"status": "error", "message": "Internal error"}

        # Use whichever signature header is present
        signature = x_signature or x_hub_signature or ""
        if not adapter.validate_webhook(body, signature):
            logger.warning(f"Invalid webhook signature for connection: {connection.id}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature",
            )

        # 3. Parse JSON payload
        try:
            payload = await request.json()
        except Exception as e:
            logger.error(f"Invalid JSON in webhook payload: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid JSON payload",
            ) from None

        # 4. Extract webhook ID for idempotency
        try:
            webhook_id = adapter.extract_webhook_id(payload)
        except Exception as e:
            logger.error(f"Failed to extract webhook ID: {e}")
            # Generate fallback ID from payload hash
            webhook_id = hashlib.sha256(body).hexdigest()[:32]

        # Extract event type (provider-specific, with fallback)
        event_type = (
            payload.get("type")
            or payload.get("event")
            or payload.get("action")
            or "unknown"
        )

        # Calculate payload hash for debugging
        payload_hash = hashlib.sha256(body).hexdigest()

        # 5. Check idempotency - INSERT ON CONFLICT DO NOTHING
        stmt = (
            pg_insert(WebhookEvent)
            .values(
                connection_id=connection.id,
                webhook_id=webhook_id,
                event_type=event_type,
                payload_hash=payload_hash,
                status="received",
            )
            .on_conflict_do_nothing(constraint="uq_webhook_event_idempotency")
            .returning(WebhookEvent.id)
        )

        result = await db.execute(stmt)
        row = result.fetchone()

        if row is None:
            # Conflict - duplicate webhook
            logger.info(f"Duplicate webhook ignored: {webhook_id} for {connection.id}")
            return {"status": "duplicate"}

        event_id = row[0]

        # 6. COMMIT WebhookEvent first - ensures it exists before job references it
        # This prevents orphaned jobs if the commit fails (e.g., concurrent duplicate)
        await db.commit()

        # 7. Queue job for async processing (now safe - WebhookEvent is durable)
        queue = get_job_queue()
        job = await queue.enqueue(
            job_type=DEFAULTS.JOB_TYPE_SYNC_INBOUND,
            payload={
                "connection_id": str(connection.id),
                "webhook_event_id": str(event_id),
                "webhook_id": webhook_id,
                "event_type": event_type,
                "payload": payload,
            },
        )

        # 8. Update WebhookEvent with job reference (separate transaction)
        await db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == event_id)
            .values(status="queued", job_id=job.id)
        )
        await db.commit()

        logger.info(f"Webhook queued: {webhook_id} -> job {job.id}")
        return {"status": "ok", "job_id": str(job.id)}

    return router
