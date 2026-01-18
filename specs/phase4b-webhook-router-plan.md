# Phase 4b: Webhook Router - Implementation Plan

> **Status**: Ready for implementation
> **Author**: Claude + Dug
> **Created**: 2025-01-17
> **Branch**: `feature/phase4a-connection-model` (continuing from 4a)

---

## Overview

Phase 4b adds connection-aware webhook infrastructure with idempotency. The webhook router receives webhooks from external providers, validates them, deduplicates using `WebhookEvent`, and queues jobs for async processing.

### Endpoint

```
POST /webhooks/connections/{webhook_path}
```

### Flow (Option A - Infrastructure Only)

```
1. Receive webhook at /webhooks/connections/{webhook_path}
2. Look up Connection by webhook_path (registry.get_connection_by_webhook_path)
   └─ 404 if not found
3. Get adapter for connection (registry.get_adapter_for_connection)
   └─ 503 if connection disabled
4. Validate signature (adapter.validate_webhook(payload, signature))
   └─ 401 if invalid
5. Parse JSON payload
   └─ 400 if invalid JSON
6. Extract webhook_id (adapter.extract_webhook_id(payload))
7. Check idempotency (INSERT WebhookEvent ON CONFLICT DO NOTHING)
   └─ 200 OK if duplicate (already processed)
8. Queue job (get_job_queue().enqueue(DEFAULTS.JOB_TYPE_SYNC_INBOUND, ...))
9. Update WebhookEvent status to "queued" with job_id
10. Return 200 OK
```

**Key principle**: Always return 200 to prevent provider retries on internal errors. Log errors internally.

---

## Files to Create/Update

### 1. `atoms/integrations/models.py` (UPDATE)

Add `WebhookEvent` model (infrastructure table like `SyncRecord`):

```python
class WebhookEvent(Base):
    """Track processed webhooks for deduplication.

    Uses raw Base (not BasePattern) - infrastructure table like JobRecord.
    Prevents duplicate processing when providers retry webhook delivery.

    Retention: DEFAULTS.WEBHOOK_EVENT_TTL_DAYS (7 days) - cleanup job removes old entries.

    Attributes:
        id: Event identifier (UUID, server-generated)
        connection_id: Which connection received this webhook
        webhook_id: Unique ID from adapter.extract_webhook_id()
        event_type: Provider event type (e.g., "issue.updated", "task.created")
        payload_hash: SHA256 of payload for debugging
        received_at: When webhook was received
        status: Processing status (received, queued, processing, completed, failed)
        job_id: Reference to queued job (if any)
        error_message: Error details if failed
    """
    __tablename__ = "webhook_events"

    id = Column(
        PostgresUUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=text("gen_random_uuid()"),
        comment="Webhook event identifier",
    )

    # Connection reference
    connection_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("connections.id"),
        nullable=False,
        index=True,
        comment="Connection that received this webhook",
    )

    # Idempotency key - from adapter.extract_webhook_id()
    webhook_id = Column(
        String(200),
        nullable=False,
        comment="Unique webhook ID from provider (for deduplication)",
    )

    # Event metadata
    event_type = Column(
        String(100),
        nullable=False,
        comment="Provider event type (e.g., 'issue.updated')",
    )
    payload_hash = Column(
        String(64),
        nullable=True,
        comment="SHA256 of payload (for debugging)",
    )

    # Timestamps
    received_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="When webhook was received",
    )

    # Processing state
    status = Column(
        String(20),
        nullable=False,
        default="received",
        comment="Status: received, queued, processing, completed, failed",
    )
    job_id = Column(
        PostgresUUID(as_uuid=True),
        nullable=True,
        comment="Reference to queued job (no FK for independence)",
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="Error details if processing failed",
    )

    __table_args__ = (
        # Idempotency: one entry per connection + webhook_id
        UniqueConstraint(
            "connection_id",
            "webhook_id",
            name="uq_webhook_event_idempotency",
        ),
        # Cleanup: find old events by received_at
        Index("ix_webhook_events_received_at", "received_at"),
        # Status queries
        Index("ix_webhook_events_status", "status"),
    )
```

### 2. `atoms/integrations/router.py` (NEW)

Create webhook router:

```python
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

import hashlib
import logging
from collections.abc import AsyncGenerator, Callable
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import get_db
from pattern_stack.atoms.integrations.constants import DEFAULTS
from pattern_stack.atoms.integrations.models import WebhookEvent
from pattern_stack.atoms.integrations.registry import IntegrationRegistry
from pattern_stack.atoms.jobs import get_job_queue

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
            )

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
        stmt = pg_insert(WebhookEvent).values(
            connection_id=connection.id,
            webhook_id=webhook_id,
            event_type=event_type,
            payload_hash=payload_hash,
            status="received",
        ).on_conflict_do_nothing(
            constraint="uq_webhook_event_idempotency"
        ).returning(WebhookEvent.id)

        result = await db.execute(stmt)
        row = result.fetchone()

        if row is None:
            # Conflict - duplicate webhook
            logger.info(f"Duplicate webhook ignored: {webhook_id} for {connection.id}")
            return {"status": "duplicate"}

        event_id = row[0]

        # 6. Queue job for async processing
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

        # 7. Update WebhookEvent with job reference
        from sqlalchemy import update

        await db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == event_id)
            .values(status="queued", job_id=job.id)
        )
        await db.commit()

        logger.info(f"Webhook queued: {webhook_id} -> job {job.id}")
        return {"status": "ok", "job_id": str(job.id)}

    return router
```

### 3. `atoms/integrations/constants.py` (UPDATE)

Add webhook cleanup job type:

```python
# Add to IntegrationDefaults:
JOB_TYPE_CLEANUP_WEBHOOKS: str = "integration.cleanup_webhooks"
```

### 4. `atoms/integrations/__init__.py` (UPDATE)

Export new components:

```python
from pattern_stack.atoms.integrations.models import WebhookEvent
from pattern_stack.atoms.integrations.router import create_webhook_router

__all__ = [
    # ... existing exports ...
    "WebhookEvent",
    "create_webhook_router",
]
```

### 5. Tests: `__tests__/atoms/integrations/test_webhook_router.py` (NEW)

Comprehensive test file:

```python
"""Tests for webhook router."""

import hashlib
import pytest
from dataclasses import dataclass
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient

from pattern_stack.atoms.integrations.adapter import IntegrationAdapter, DiscoveredState
from pattern_stack.atoms.integrations.models import Connection, WebhookEvent
from pattern_stack.atoms.integrations.registry import IntegrationRegistry
from pattern_stack.atoms.integrations.router import create_webhook_router
from pattern_stack.atoms.integrations.encryption import encrypt_config, generate_key


@dataclass(frozen=True)
class MockAdapterConfig:
    api_key: str
    webhook_secret: str = "test-secret"


class MockAdapter(IntegrationAdapter[MockAdapterConfig]):
    config_class = MockAdapterConfig

    async def push(self, entity_type, entity_id, data):
        return f"external-{entity_id}"

    async def pull(self, external_id):
        return {"id": external_id}

    async def discover_states(self, entity_type):
        return [DiscoveredState("1", "Done")]

    def validate_webhook(self, payload: bytes, signature: str) -> bool:
        # Simple validation: signature must equal "valid"
        return signature == "valid"

    def extract_webhook_id(self, payload: dict) -> str:
        return payload.get("id", hashlib.sha256(str(payload).encode()).hexdigest()[:16])


class TestWebhookRouter:
    """Tests for create_webhook_router."""

    @pytest.fixture
    def encryption_key(self):
        return generate_key()

    @pytest.fixture
    def connection(self, encryption_key):
        return Connection(
            id=uuid4(),
            provider_type="mock",
            name="Test Connection",
            webhook_path="test_webhook",
            config_encrypted=encrypt_config(
                {"api_key": "test", "webhook_secret": "test-secret"},
                encryption_key,
            ),
            enabled=True,
        )

    @pytest.fixture
    def registry(self, connection):
        registry = IntegrationRegistry()
        registry.register_connection(connection, MockAdapter)
        return registry

    @pytest.fixture
    def app(self, registry, encryption_key):
        app = FastAPI()
        router = create_webhook_router(registry, encryption_key)
        app.include_router(router, prefix="/webhooks")
        return app

    @pytest.fixture
    def client(self, app):
        return TestClient(app)

    def test_webhook_unknown_path_returns_404(self, client):
        response = client.post(
            "/webhooks/connections/unknown_path",
            json={"id": "test"},
            headers={"X-Signature": "valid"},
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_webhook_invalid_signature_returns_401(self, client):
        response = client.post(
            "/webhooks/connections/test_webhook",
            json={"id": "test"},
            headers={"X-Signature": "invalid"},
        )
        assert response.status_code == 401
        assert "signature" in response.json()["detail"].lower()

    def test_webhook_valid_request_returns_200(self, client):
        response = client.post(
            "/webhooks/connections/test_webhook",
            json={"id": "webhook-123", "type": "task.created"},
            headers={"X-Signature": "valid"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "job_id" in data

    def test_webhook_duplicate_returns_duplicate_status(self, client):
        payload = {"id": "duplicate-test", "type": "task.updated"}
        headers = {"X-Signature": "valid"}

        # First request
        response1 = client.post(
            "/webhooks/connections/test_webhook",
            json=payload,
            headers=headers,
        )
        assert response1.status_code == 200
        assert response1.json()["status"] == "ok"

        # Duplicate request
        response2 = client.post(
            "/webhooks/connections/test_webhook",
            json=payload,
            headers=headers,
        )
        assert response2.status_code == 200
        assert response2.json()["status"] == "duplicate"

    def test_webhook_disabled_connection_returns_503(self, client, connection):
        connection.enabled = False
        response = client.post(
            "/webhooks/connections/test_webhook",
            json={"id": "test"},
            headers={"X-Signature": "valid"},
        )
        assert response.status_code == 503

    def test_webhook_invalid_json_returns_400(self, client):
        response = client.post(
            "/webhooks/connections/test_webhook",
            content=b"not valid json",
            headers={"X-Signature": "valid", "Content-Type": "application/json"},
        )
        assert response.status_code == 400


class TestWebhookEventModel:
    """Tests for WebhookEvent model."""

    def test_webhook_event_creation(self):
        event = WebhookEvent(
            connection_id=uuid4(),
            webhook_id="wh_123",
            event_type="issue.updated",
            status="received",
        )
        assert event.webhook_id == "wh_123"
        assert event.status == "received"

    def test_webhook_event_idempotency_constraint(self):
        # Test that the unique constraint name is correct
        constraints = [c.name for c in WebhookEvent.__table__.constraints]
        assert "uq_webhook_event_idempotency" in constraints
```

### 6. `__tests__/atoms/integrations/test_models.py` (UPDATE)

Add WebhookEvent tests to existing test file:

```python
# Add to existing test file:

class TestWebhookEventModel:
    """Tests for WebhookEvent infrastructure model."""

    def test_webhook_event_table_exists(self):
        assert WebhookEvent.__tablename__ == "webhook_events"

    def test_webhook_event_has_required_columns(self):
        columns = {c.name for c in WebhookEvent.__table__.columns}
        required = {
            "id", "connection_id", "webhook_id", "event_type",
            "received_at", "status", "job_id"
        }
        assert required.issubset(columns)

    def test_webhook_event_idempotency_index(self):
        constraint_names = [c.name for c in WebhookEvent.__table__.constraints]
        assert "uq_webhook_event_idempotency" in constraint_names
```

---

## Dependencies

### From Phase 4a (already complete):
- ✅ `Connection` model with `webhook_path`
- ✅ `registry.get_connection_by_webhook_path()`
- ✅ `registry.get_adapter_for_connection()`
- ✅ `adapter.extract_webhook_id()`
- ✅ `adapter.validate_webhook()`

### From Jobs Subsystem:
- ✅ `get_job_queue().enqueue()`
- ✅ `DEFAULTS.JOB_TYPE_SYNC_INBOUND`

### External Dependencies:
- ✅ `postgresql` dialect for `ON CONFLICT DO NOTHING`
- ✅ `hashlib` for SHA256 (stdlib)

---

## Key Implementation Details

### 1. Idempotency Strategy

Use PostgreSQL `INSERT ... ON CONFLICT DO NOTHING` with unique constraint:

```python
stmt = pg_insert(WebhookEvent).values(
    connection_id=connection.id,
    webhook_id=webhook_id,
    ...
).on_conflict_do_nothing(
    constraint="uq_webhook_event_idempotency"
).returning(WebhookEvent.id)

result = await db.execute(stmt)
if result.fetchone() is None:
    # Duplicate - webhook already processed
    return {"status": "duplicate"}
```

### 2. Signature Header Detection

Different providers use different headers:
- Linear: `X-Linear-Signature`
- GitHub: `X-Hub-Signature-256`
- Jira: `X-Atlassian-Webhook-Signature`
- Slack: `X-Slack-Signature`

The router accepts common patterns and passes to adapter for validation:
```python
signature = x_signature or x_hub_signature or ""
adapter.validate_webhook(body, signature)
```

### 3. Error Handling Strategy

Always return 200 to prevent provider retries:
```python
try:
    adapter = _registry.get_adapter_for_connection(...)
except Exception as e:
    logger.error(f"Failed to get adapter: {e}")
    return {"status": "error", "message": "Internal error"}
```

Only raise HTTPException for client errors (404, 401, 400).

### 4. Job Payload Structure

```python
{
    "connection_id": "uuid-string",
    "webhook_event_id": "uuid-string",
    "webhook_id": "provider-webhook-id",
    "event_type": "issue.updated",
    "payload": { ... original webhook payload ... }
}
```

---

## Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/router.py
grep -n "class WebhookEvent" pattern_stack/atoms/integrations/models.py

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/test_webhook_router.py -v
uv run pytest pattern_stack/__tests__/atoms/integrations/test_models.py -v -k webhook
```

---

## Exit Criteria

- [ ] `WebhookEvent` model created with idempotency constraint
- [ ] `create_webhook_router()` function implemented
- [ ] Router validates signature, dedupes, queues job
- [ ] Constants updated with `JOB_TYPE_CLEANUP_WEBHOOKS`
- [ ] All new components exported from `__init__.py`
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] Router tests pass
- [ ] WebhookEvent model tests pass

---

## Notes for Implementer

1. **Use existing patterns**: Look at `routers/sync.py` for FastAPI router patterns
2. **WebhookEvent uses Base, not BasePattern**: It's infrastructure like SyncRecord
3. **Don't forget `await db.commit()`** after updating WebhookEvent status
4. **Log liberally**: Webhook debugging is hard without good logs
5. **Test with real db session**: Router tests need actual database for idempotency
