"""FastAPI integration tests for event auto-configuration.

This test suite validates that event store auto-configuration works correctly
within FastAPI application context, including during app lifespan and in
health/readiness endpoints.

Note: Some tests may require BE-150 (FastAPI event system integration) to be
fully implemented. Tests use mocking where integration is not yet available.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from pattern_stack.atoms.app.factory import create_app
from pattern_stack.atoms.shared.events.factory import (
    EventStoreConfig,
    get_event_store,
    reset_event_store,
)
from pattern_stack.atoms.shared.events.types import (
    EventCategory,
    EventData,
    EventFilters,
)


@pytest.fixture(autouse=True)
def reset_store():
    """Reset the event store before each test."""
    reset_event_store()
    yield
    reset_event_store()


@pytest.fixture
def sample_event_data():
    """Create sample event data for testing."""
    return EventData(
        event_category=EventCategory.STATE,
        event_type="test.fastapi",
        entity_type="TestEntity",
        entity_id=uuid4(),
        state_from="pending",
        state_to="active",
        metadata={"test": "fastapi"},
        user_id=uuid4(),
        timestamp=datetime.now(UTC),
    )


@pytest.mark.integration
class TestFastAPIAppWithEventStore:
    """Test FastAPI app integration with event store."""

    def test_app_creation_with_memory_backend(self, monkeypatch):
        """Test that FastAPI app can be created with memory event backend."""
        # Configure event store before creating app
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Create app with test settings
        mock_settings = MagicMock()
        mock_settings.APP_NAME = "Test App"
        mock_settings.APP_VERSION = "1.0.0"
        mock_settings.DEBUG = True
        mock_settings.ENVIRONMENT = "test"
        mock_settings.CORS_ALLOW_CREDENTIALS = False
        mock_settings.CORS_ALLOW_METHODS = ["*"]
        mock_settings.CORS_ALLOW_HEADERS = ["*"]
        mock_settings.get_cors_allow_origins = MagicMock(return_value=["*"])

        app = create_app(mock_settings)

        # Event store should be initialized
        store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

        assert isinstance(store, MemoryEventStore)
        assert app is not None

    def test_app_startup_with_event_store(self, monkeypatch):
        """Test that app startup doesn't interfere with event store."""
        # Configure event store
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Create app
        mock_settings = MagicMock()
        mock_settings.APP_NAME = "Test App"
        mock_settings.APP_VERSION = "1.0.0"
        mock_settings.DEBUG = True
        mock_settings.ENVIRONMENT = "test"
        mock_settings.CORS_ALLOW_CREDENTIALS = False
        mock_settings.CORS_ALLOW_METHODS = ["*"]
        mock_settings.CORS_ALLOW_HEADERS = ["*"]
        mock_settings.get_cors_allow_origins = MagicMock(return_value=["*"])

        app = create_app(mock_settings)

        # Use test client to trigger lifespan
        with TestClient(app) as client:
            # Event store should still be accessible
            store = get_event_store()
            assert store is not None

            # Health endpoint should work
            response = client.get("/health")
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"


@pytest.mark.integration
class TestEventStoreHealthEndpoint:
    """Test event store health check integration with FastAPI endpoints."""

    @pytest.mark.asyncio
    async def test_event_store_health_check_standalone(self):
        """Test standalone event store health check."""
        from pattern_stack.atoms.shared.events.factory import get_event_store_health

        # Configure with memory backend
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Get health
        health = await get_event_store_health()

        assert health["status"] == "healthy"
        assert health["backend"] == "memory"

    @pytest.mark.asyncio
    async def test_event_store_health_with_database(self, database_url, db):
        """Test event store health check with database backend."""
        from pattern_stack.atoms.shared.events.factory import get_event_store_health

        # Configure with database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        # Get health
        health = await get_event_store_health()

        assert health["status"] == "healthy"
        assert health["backend"] == "database"


@pytest.mark.integration
class TestEventEmissionInFastAPIContext:
    """Test event emission within FastAPI request context."""

    @pytest.mark.asyncio
    async def test_event_emission_during_request(self, sample_event_data, monkeypatch):
        """Test that events can be emitted during FastAPI request handling."""
        # Configure event store
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Create a simple endpoint that emits an event
        mock_settings = MagicMock()
        mock_settings.APP_NAME = "Test App"
        mock_settings.APP_VERSION = "1.0.0"
        mock_settings.DEBUG = True
        mock_settings.ENVIRONMENT = "test"
        mock_settings.CORS_ALLOW_CREDENTIALS = False
        mock_settings.CORS_ALLOW_METHODS = ["*"]
        mock_settings.CORS_ALLOW_HEADERS = ["*"]
        mock_settings.get_cors_allow_origins = MagicMock(return_value=["*"])

        app = create_app(mock_settings)

        # Add a test endpoint that emits an event
        @app.get("/test/emit")
        async def emit_test_event():
            store = get_event_store()
            event = await store.emit(sample_event_data)
            return {"event_id": str(event.id)}

        # Use test client to call the endpoint
        with TestClient(app) as client:
            response = client.get("/test/emit")
            assert response.status_code == 200
            data = response.json()
            assert "event_id" in data


@pytest.mark.integration
class TestEventStoreLifecycle:
    """Test event store lifecycle within FastAPI app lifecycle."""

    def test_event_store_persists_across_requests(self, monkeypatch, sample_event_data):
        """Test that event store state persists across multiple requests."""
        # Configure event store
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Create app
        mock_settings = MagicMock()
        mock_settings.APP_NAME = "Test App"
        mock_settings.APP_VERSION = "1.0.0"
        mock_settings.DEBUG = True
        mock_settings.ENVIRONMENT = "test"
        mock_settings.CORS_ALLOW_CREDENTIALS = False
        mock_settings.CORS_ALLOW_METHODS = ["*"]
        mock_settings.CORS_ALLOW_HEADERS = ["*"]
        mock_settings.get_cors_allow_origins = MagicMock(return_value=["*"])

        app = create_app(mock_settings)

        event_ids = []

        # Add endpoints for testing
        @app.post("/test/emit")
        async def emit_event():
            store = get_event_store()
            event = await store.emit(sample_event_data)
            event_ids.append(str(event.id))
            return {"event_id": str(event.id)}

        @app.get("/test/count")
        async def count_events():
            store = get_event_store()
            filters = EventFilters(event_type="test.fastapi")
            events = await store.query(filters=filters)
            return {"count": len(events)}

        # Use test client
        with TestClient(app) as client:
            # Emit multiple events
            for _ in range(3):
                response = client.post("/test/emit")
                assert response.status_code == 200

            # Query count
            response = client.get("/test/count")
            assert response.status_code == 200
            data = response.json()
            assert data["count"] == 3

    def test_event_store_reset_between_app_instances(self, monkeypatch):
        """Test that event store can be reset between app instances."""
        # Configure event store
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Get initial store instance
        store1 = get_event_store()

        # Reset
        reset_event_store()

        # Reconfigure
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Get new store instance
        store2 = get_event_store()

        # Should be different instances
        assert store1 is not store2


@pytest.mark.integration
class TestConcurrentRequestsWithEventStore:
    """Test concurrent requests using event store."""

    @pytest.mark.asyncio
    async def test_concurrent_event_emission(self, monkeypatch, sample_event_data):
        """Test concurrent event emission from multiple requests."""
        import asyncio

        # Configure event store
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        store = get_event_store()

        # Simulate concurrent requests emitting events
        async def emit_event(index: int):
            event_data = EventData(
                event_category=EventCategory.ACTIVITY,
                event_type=f"test.concurrent_{index}",
                entity_type="TestEntity",
                entity_id=uuid4(),
                metadata={"index": index},
                timestamp=datetime.now(UTC),
            )
            return await store.emit(event_data)

        # Emit events concurrently
        tasks = [emit_event(i) for i in range(10)]
        events = await asyncio.gather(*tasks)

        # All should succeed
        assert len(events) == 10
        assert all(e is not None for e in events)


@pytest.mark.integration
@pytest.mark.postgres
class TestFastAPIWithDatabaseBackend:
    """Test FastAPI app integration with database event backend."""

    def test_app_with_database_backend(self, database_url, db, monkeypatch):
        """Test FastAPI app with database event backend."""
        # Configure with database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        # Create app
        mock_settings = MagicMock()
        mock_settings.APP_NAME = "Test App"
        mock_settings.APP_VERSION = "1.0.0"
        mock_settings.DEBUG = True
        mock_settings.ENVIRONMENT = "test"
        mock_settings.CORS_ALLOW_CREDENTIALS = False
        mock_settings.CORS_ALLOW_METHODS = ["*"]
        mock_settings.CORS_ALLOW_HEADERS = ["*"]
        mock_settings.get_cors_allow_origins = MagicMock(return_value=["*"])

        app = create_app(mock_settings)

        # Event store should be database backend
        store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.database import (
            DatabaseEventStore,
        )

        assert isinstance(store, DatabaseEventStore)
        assert app is not None

    @pytest.mark.asyncio
    async def test_database_events_persist_across_requests(
        self, database_url, db, sample_event_data, monkeypatch
    ):
        """Test that database events persist across requests."""
        # Configure with database
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )

        # Create app
        mock_settings = MagicMock()
        mock_settings.APP_NAME = "Test App"
        mock_settings.APP_VERSION = "1.0.0"
        mock_settings.DEBUG = True
        mock_settings.ENVIRONMENT = "test"
        mock_settings.CORS_ALLOW_CREDENTIALS = False
        mock_settings.CORS_ALLOW_METHODS = ["*"]
        mock_settings.CORS_ALLOW_HEADERS = ["*"]
        mock_settings.get_cors_allow_origins = MagicMock(return_value=["*"])

        app = create_app(mock_settings)

        # Add test endpoint
        @app.post("/test/emit")
        async def emit_event():
            store = get_event_store()
            event = await store.emit(sample_event_data)
            return {"event_id": str(event.id)}

        @app.get("/test/query")
        async def query_events():
            store = get_event_store()
            filters = EventFilters(event_type="test.fastapi")
            events = await store.query(filters=filters)
            return {"count": len(events), "events": [str(e.id) for e in events]}

        # Use test client
        with TestClient(app) as client:
            # Emit event
            emit_response = client.post("/test/emit")
            assert emit_response.status_code == 200
            event_id = emit_response.json()["event_id"]

            # Query events
            query_response = client.get("/test/query")
            assert query_response.status_code == 200
            data = query_response.json()
            assert data["count"] >= 1
            assert event_id in data["events"]


@pytest.mark.integration
class TestEventStoreConfigurationErrors:
    """Test error handling in FastAPI context."""

    def test_invalid_backend_in_app_context(self, monkeypatch):
        """Test that invalid backend configuration is handled in app context."""
        # Try to configure with invalid backend
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "invalid"

        with (
            patch(
                "pattern_stack.atoms.config.settings.get_settings",
                return_value=mock_settings,
            ),
            pytest.raises(ValueError, match="Unknown event backend"),
        ):
            # Should raise error when trying to get event store
            get_event_store()


@pytest.mark.integration
class TestEventStoreInReadyEndpoint:
    """Test potential event store integration in ready endpoint.

    Note: This tests the pattern for future integration. Full implementation
    may require BE-150.
    """

    @pytest.mark.asyncio
    async def test_event_store_health_in_ready_check_pattern(self):
        """Test pattern for including event store health in ready check."""
        from pattern_stack.atoms.shared.events.factory import get_event_store_health

        # Configure event store
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        # Get event store health
        event_health = await get_event_store_health()

        # This is the pattern that could be integrated into /ready endpoint
        assert event_health["status"] == "healthy"

        # Future integration would include this in ready endpoint checks
        ready_checks = {
            "database": True,
            "dependencies": True,
            "cache": None,
            "events": event_health["status"] == "healthy",  # Future integration
        }

        # Overall ready status
        required_checks = {k: v for k, v in ready_checks.items() if v is not None}
        all_ready = all(required_checks.values())
        assert all_ready is True
