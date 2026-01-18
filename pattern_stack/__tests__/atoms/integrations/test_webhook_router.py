"""Tests for webhook router."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from pattern_stack.atoms.integrations.adapter import DiscoveredState, IntegrationAdapter
from pattern_stack.atoms.integrations.encryption import encrypt_config, generate_key
from pattern_stack.atoms.integrations.models import Connection, WebhookEvent
from pattern_stack.atoms.integrations.registry import IntegrationRegistry
from pattern_stack.atoms.integrations.router import create_webhook_router

# Import shared database fixtures (PostgreSQL via testcontainers)
# These are imported to make fixtures available to pytest
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
)
from pattern_stack.testing.fixtures.postgres import postgres_container  # noqa: F401


@dataclass(frozen=True)
class MockAdapterConfig:
    """Mock adapter configuration for testing."""

    api_key: str
    webhook_secret: str = "test-secret"


class MockAdapter(IntegrationAdapter[MockAdapterConfig]):
    """Mock adapter for testing webhook router."""

    config_class = MockAdapterConfig

    async def push(self, entity_type: str, entity_id: Any, data: dict[str, Any]) -> str:
        """Mock push operation."""
        return f"external-{entity_id}"

    async def pull(self, external_id: str) -> dict[str, Any]:
        """Mock pull operation."""
        return {"id": external_id}

    async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
        """Mock state discovery."""
        return [DiscoveredState("1", "Done")]

    def validate_webhook(self, payload: bytes, signature: str) -> bool:
        """Simple validation: signature must equal 'valid'."""
        return signature == "valid"

    def extract_webhook_id(self, payload: dict[str, Any]) -> str:
        """Extract webhook ID from payload."""
        return payload.get("id", hashlib.sha256(str(payload).encode()).hexdigest()[:16])


@pytest.mark.asyncio
class TestWebhookRouter:
    """Tests for create_webhook_router."""

    @pytest.fixture
    def encryption_key(self) -> bytes:
        """Generate encryption key for tests."""
        return generate_key()

    @pytest.fixture
    async def connection(
        self,
        encryption_key: bytes,
        db,
    ) -> Connection:
        """Create and persist a test connection."""
        connection = Connection(
            provider_type="mock",
            name="Test Connection",
            webhook_path="test_webhook",
            config_encrypted=encrypt_config(
                {"api_key": "test", "webhook_secret": "test-secret"},
                encryption_key,
            ),
            enabled=True,
        )
        db.add(connection)
        await db.flush()
        return connection

    @pytest.fixture
    def registry(self, connection: Connection) -> IntegrationRegistry:
        """Create registry with test connection."""
        registry = IntegrationRegistry()
        registry.register_connection(connection, MockAdapter)
        return registry

    @pytest.fixture
    def app(
        self,
        registry: IntegrationRegistry,
        encryption_key: bytes,
        db,
    ) -> FastAPI:
        """Create FastAPI app with webhook router."""
        app = FastAPI()

        # Create custom db dependency that yields our test session
        async def get_test_db():
            yield db

        router = create_webhook_router(
            registry,
            encryption_key,
            db_dependency=get_test_db,
        )
        app.include_router(router, prefix="/webhooks")
        return app

    @pytest.fixture
    async def client(self, app: FastAPI) -> AsyncClient:
        """Create async test client."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client

    async def test_webhook_unknown_path_returns_404(self, client: AsyncClient) -> None:
        """Webhook for unknown path returns 404."""
        response = await client.post(
            "/webhooks/connections/unknown_path",
            json={"id": "test"},
            headers={"X-Signature": "valid"},
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    async def test_webhook_invalid_signature_returns_401(
        self, client: AsyncClient
    ) -> None:
        """Webhook with invalid signature returns 401."""
        response = await client.post(
            "/webhooks/connections/test_webhook",
            json={"id": "test"},
            headers={"X-Signature": "invalid"},
        )
        assert response.status_code == 401
        assert "signature" in response.json()["detail"].lower()

    async def test_webhook_valid_request_returns_200(self, client: AsyncClient) -> None:
        """Valid webhook request returns 200 with job_id."""
        # Mock the job queue to avoid actual job creation
        mock_job = AsyncMock()
        mock_job.id = uuid4()

        mock_queue = AsyncMock()
        mock_queue.enqueue = AsyncMock(return_value=mock_job)

        with patch(
            "pattern_stack.atoms.integrations.router.get_job_queue",
            return_value=mock_queue,
        ):
            response = await client.post(
                "/webhooks/connections/test_webhook",
                json={"id": "webhook-123", "type": "task.created"},
                headers={"X-Signature": "valid"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "job_id" in data

    async def test_webhook_duplicate_returns_duplicate_status(
        self, client: AsyncClient
    ) -> None:
        """Duplicate webhook returns status: duplicate."""
        payload = {"id": "duplicate-test", "type": "task.updated"}
        headers = {"X-Signature": "valid"}

        # Mock the job queue
        mock_job = AsyncMock()
        mock_job.id = uuid4()

        mock_queue = AsyncMock()
        mock_queue.enqueue = AsyncMock(return_value=mock_job)

        with patch(
            "pattern_stack.atoms.integrations.router.get_job_queue",
            return_value=mock_queue,
        ):
            # First request - should succeed
            response1 = await client.post(
                "/webhooks/connections/test_webhook",
                json=payload,
                headers=headers,
            )
            assert response1.status_code == 200
            assert response1.json()["status"] == "ok"

            # Duplicate request - should return duplicate status
            response2 = await client.post(
                "/webhooks/connections/test_webhook",
                json=payload,
                headers=headers,
            )
            assert response2.status_code == 200
            assert response2.json()["status"] == "duplicate"

    async def test_webhook_disabled_connection_returns_503(
        self,
        encryption_key: bytes,
        db,
    ) -> None:
        """Webhook for disabled connection returns 503."""
        # Create a disabled connection
        connection = Connection(
            provider_type="mock",
            name="Disabled Connection",
            webhook_path="disabled_webhook",
            config_encrypted=encrypt_config(
                {"api_key": "test", "webhook_secret": "test-secret"},
                encryption_key,
            ),
            enabled=False,
        )
        db.add(connection)
        await db.flush()

        # Register in registry
        registry = IntegrationRegistry()
        registry.register_connection(connection, MockAdapter)

        app = FastAPI()

        async def get_test_db():
            yield db

        router = create_webhook_router(
            registry,
            encryption_key,
            db_dependency=get_test_db,
        )
        app.include_router(router, prefix="/webhooks")

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/webhooks/connections/disabled_webhook",
                json={"id": "test"},
                headers={"X-Signature": "valid"},
            )

        assert response.status_code == 503
        assert "disabled" in response.json()["detail"].lower()

    async def test_webhook_invalid_json_returns_400(self, client: AsyncClient) -> None:
        """Webhook with invalid JSON returns 400."""
        response = await client.post(
            "/webhooks/connections/test_webhook",
            content=b"not valid json",
            headers={"X-Signature": "valid", "Content-Type": "application/json"},
        )
        assert response.status_code == 400

    async def test_webhook_uses_hub_signature_header(self, client: AsyncClient) -> None:
        """Webhook correctly uses X-Hub-Signature-256 header."""
        mock_job = AsyncMock()
        mock_job.id = uuid4()

        mock_queue = AsyncMock()
        mock_queue.enqueue = AsyncMock(return_value=mock_job)

        with patch(
            "pattern_stack.atoms.integrations.router.get_job_queue",
            return_value=mock_queue,
        ):
            response = await client.post(
                "/webhooks/connections/test_webhook",
                json={"id": "hub-test", "type": "push"},
                headers={"X-Hub-Signature-256": "valid"},
            )

        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestWebhookEventModel:
    """Tests for WebhookEvent model."""

    def test_webhook_event_creation(self) -> None:
        """Can create WebhookEvent instance."""
        event = WebhookEvent(
            connection_id=uuid4(),
            webhook_id="wh_123",
            event_type="issue.updated",
            status="received",
        )
        assert event.webhook_id == "wh_123"
        assert event.status == "received"
        assert event.event_type == "issue.updated"

    def test_webhook_event_table_name(self) -> None:
        """WebhookEvent has correct table name."""
        assert WebhookEvent.__tablename__ == "webhook_events"

    def test_webhook_event_has_required_columns(self) -> None:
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

    def test_webhook_event_idempotency_constraint(self) -> None:
        """WebhookEvent has unique constraint for idempotency."""
        constraint_names = [c.name for c in WebhookEvent.__table__.constraints]
        assert "uq_webhook_event_idempotency" in constraint_names

    def test_webhook_event_indexes(self) -> None:
        """WebhookEvent has proper indexes."""
        index_names = [idx.name for idx in WebhookEvent.__table__.indexes]
        assert "ix_webhook_events_received_at" in index_names
        assert "ix_webhook_events_status" in index_names


@pytest.fixture
def sample_config() -> bytes:
    """Create sample encrypted config for tests."""
    return encrypt_config(
        {"api_key": "test_key", "base_url": "https://api.test"},
        generate_key(),
    )


@pytest.mark.asyncio
class TestWebhookEventDatabase:
    """Database tests for WebhookEvent."""

    async def test_create_webhook_event(
        self,
        db,
        sample_config,
    ) -> None:
        """Can create and persist WebhookEvent."""
        # First create a connection
        connection = Connection(
            provider_type="test",
            name="Test Connection",
            webhook_path="wh_event_test",
            config_encrypted=sample_config,
        )
        db.add(connection)
        await db.flush()

        event = WebhookEvent(
            connection_id=connection.id,
            webhook_id="db_test_wh_001",
            event_type="task.created",
            payload_hash="abc123",
            status="received",
        )
        db.add(event)
        await db.flush()

        assert event.id is not None
        assert event.received_at is not None

    async def test_webhook_event_unique_constraint(
        self,
        db,
        sample_config,
    ) -> None:
        """Duplicate webhook_id for same connection is rejected."""
        from sqlalchemy.exc import IntegrityError

        # First create a connection
        connection = Connection(
            provider_type="test",
            name="Unique Test Connection",
            webhook_path="wh_unique_test",
            config_encrypted=sample_config,
        )
        db.add(connection)
        await db.flush()

        event1 = WebhookEvent(
            connection_id=connection.id,
            webhook_id="unique_test_001",
            event_type="task.created",
            status="received",
        )
        db.add(event1)
        await db.flush()

        # Try to create duplicate
        event2 = WebhookEvent(
            connection_id=connection.id,
            webhook_id="unique_test_001",  # Same webhook_id
            event_type="task.updated",
            status="received",
        )
        db.add(event2)

        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_webhook_event_different_connections_ok(
        self,
        db,
        sample_config,
    ) -> None:
        """Same webhook_id for different connections is allowed."""
        # Create two connections
        conn1 = Connection(
            provider_type="test",
            name="Connection 1",
            webhook_path="wh_conn1",
            config_encrypted=sample_config,
        )
        conn2 = Connection(
            provider_type="test",
            name="Connection 2",
            webhook_path="wh_conn2",
            config_encrypted=sample_config,
        )
        db.add_all([conn1, conn2])
        await db.flush()

        event1 = WebhookEvent(
            connection_id=conn1.id,
            webhook_id="shared_wh_id",
            event_type="task.created",
            status="received",
        )
        event2 = WebhookEvent(
            connection_id=conn2.id,
            webhook_id="shared_wh_id",  # Same webhook_id, different connection
            event_type="task.created",
            status="received",
        )

        db.add_all([event1, event2])
        await db.flush()

        assert event1.id != event2.id
