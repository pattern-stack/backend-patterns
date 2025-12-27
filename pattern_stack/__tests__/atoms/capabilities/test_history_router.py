"""Tests for history router factory."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import APIRouter, FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.capabilities import HistoryCapability
from pattern_stack.atoms.capabilities.routers.history import (
    HistoryEventResponse,
    HistoryListResponse,
    create_history_router,
)
from pattern_stack.atoms.shared.events import (
    EventCategory,
    EventData,
    get_event_store,
)


@pytest.fixture
def capability() -> HistoryCapability:
    """Create a standard HistoryCapability for testing."""
    return HistoryCapability(
        track_changes=True,
        track_state=True,
        expose_api=True,
    )


@pytest.fixture
def app(db: AsyncSession, capability: HistoryCapability) -> FastAPI:
    """Create FastAPI app with history router for testing."""
    app = FastAPI()

    async def test_get_db():
        yield db

    router = create_history_router(
        entity_type="Order",
        capability=capability,
        db_dependency=test_get_db,
    )

    # Mount with entity_id path parameter
    app.include_router(router, prefix="/orders/{entity_id}")

    return app


@pytest.fixture
async def client(app: FastAPI) -> AsyncClient:
    """Create async HTTP client for testing."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.unit
class TestCreateHistoryRouter:
    """Test create_history_router factory function."""

    def test_creates_router(self) -> None:
        """Test that factory creates an APIRouter."""
        capability = HistoryCapability()
        router = create_history_router("Order", capability)

        assert isinstance(router, APIRouter)

    def test_router_has_correct_prefix(self) -> None:
        """Test router has correct prefix."""
        capability = HistoryCapability()
        router = create_history_router("Order", capability, prefix="/custom/history")

        assert router.prefix == "/custom/history"

    def test_router_has_correct_default_tags(self) -> None:
        """Test router has correct default tags."""
        capability = HistoryCapability()
        router = create_history_router("Order", capability)

        assert router.tags == ["order-history"]

    def test_router_has_custom_tags(self) -> None:
        """Test router accepts custom tags."""
        capability = HistoryCapability()
        router = create_history_router("Order", capability, tags=["custom", "tags"])

        assert router.tags == ["custom", "tags"]

    def test_router_has_history_endpoint(self) -> None:
        """Test router has the history endpoint."""
        capability = HistoryCapability()
        router = create_history_router("Order", capability, prefix="/history")

        assert len(router.routes) > 0

        route_paths = {route.path for route in router.routes}
        assert "/history" in route_paths

    def test_router_accepts_custom_db_dependency(self) -> None:
        """Test router accepts custom db_dependency parameter."""

        async def custom_get_db():
            yield None

        capability = HistoryCapability()
        router = create_history_router(
            "Order",
            capability,
            db_dependency=custom_get_db,
        )

        assert router is not None
        assert len(router.routes) > 0


@pytest.mark.unit
class TestHistoryEventResponse:
    """Test HistoryEventResponse model."""

    def test_change_event_response(self) -> None:
        """Test response model for change event."""
        event = HistoryEventResponse(
            id=uuid4(),
            category="change",
            timestamp=datetime.now(UTC),
            user_id=uuid4(),
            field_name="price",
            old_value=100.00,
            new_value=125.00,
        )

        assert event.category == "change"
        assert event.field_name == "price"
        assert event.old_value == 100.00
        assert event.new_value == 125.00
        assert event.state_from is None
        assert event.state_to is None

    def test_state_event_response(self) -> None:
        """Test response model for state event."""
        event = HistoryEventResponse(
            id=uuid4(),
            category="state",
            timestamp=datetime.now(UTC),
            user_id=uuid4(),
            state_from="pending",
            state_to="confirmed",
        )

        assert event.category == "state"
        assert event.state_from == "pending"
        assert event.state_to == "confirmed"
        assert event.field_name is None
        assert event.old_value is None
        assert event.new_value is None

    def test_event_without_user(self) -> None:
        """Test response model without user_id."""
        event = HistoryEventResponse(
            id=uuid4(),
            category="change",
            timestamp=datetime.now(UTC),
            field_name="status",
            old_value="draft",
            new_value="active",
        )

        assert event.user_id is None


@pytest.mark.unit
class TestHistoryListResponse:
    """Test HistoryListResponse model."""

    def test_empty_list(self) -> None:
        """Test response with empty items."""
        response = HistoryListResponse(
            items=[],
            total=0,
            limit=100,
            offset=0,
        )

        assert len(response.items) == 0
        assert response.total == 0

    def test_paginated_response(self) -> None:
        """Test response with pagination."""
        items = [
            HistoryEventResponse(
                id=uuid4(),
                category="change",
                timestamp=datetime.now(UTC),
                field_name="price",
                old_value=100,
                new_value=150,
            )
            for _ in range(10)
        ]

        response = HistoryListResponse(
            items=items,
            total=50,
            limit=10,
            offset=20,
        )

        assert len(response.items) == 10
        assert response.total == 50
        assert response.limit == 10
        assert response.offset == 20


@pytest.mark.integration
@pytest.mark.postgres
class TestHistoryEndpoint:
    """Test history endpoint with database."""

    async def test_list_empty_history(self, client: AsyncClient) -> None:
        """Test listing history when no events exist."""
        entity_id = uuid4()
        response = await client.get(f"/orders/{entity_id}/history")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["limit"] == 100
        assert data["offset"] == 0

    async def test_list_with_change_events(
        self, client: AsyncClient, db: AsyncSession
    ) -> None:
        """Test listing history with change events."""
        entity_id = uuid4()
        user_id = uuid4()

        # Create change events directly in event store
        event_store = get_event_store()

        event = EventData(
            event_category=EventCategory.CHANGE,
            event_type="Order.field_changed",
            entity_type="Order",
            entity_id=entity_id,
            field_name="price",
            old_value=100.00,
            new_value=125.00,
            user_id=user_id,
        )
        await event_store.emit(event)

        response = await client.get(f"/orders/{entity_id}/history")

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert data["total"] == 1

        item = data["items"][0]
        assert item["category"] == "change"
        assert item["field_name"] == "price"
        assert item["old_value"] == 100.00
        assert item["new_value"] == 125.00

    async def test_list_with_state_events(
        self, client: AsyncClient, db: AsyncSession
    ) -> None:
        """Test listing history with state events."""
        entity_id = uuid4()

        event_store = get_event_store()

        event = EventData(
            event_category=EventCategory.STATE,
            event_type="Order.state_changed",
            entity_type="Order",
            entity_id=entity_id,
            state_from="pending",
            state_to="confirmed",
        )
        await event_store.emit(event)

        response = await client.get(f"/orders/{entity_id}/history")

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) >= 1

        # Find the state event
        state_items = [i for i in data["items"] if i["category"] == "state"]
        assert len(state_items) >= 1

        item = state_items[0]
        assert item["state_from"] == "pending"
        assert item["state_to"] == "confirmed"

    async def test_filter_by_category(
        self, client: AsyncClient, db: AsyncSession
    ) -> None:
        """Test filtering by category."""
        entity_id = uuid4()

        event_store = get_event_store()

        # Create both change and state events
        change_event = EventData(
            event_category=EventCategory.CHANGE,
            event_type="Order.field_changed",
            entity_type="Order",
            entity_id=entity_id,
            field_name="status",
            old_value="draft",
            new_value="pending",
        )
        await event_store.emit(change_event)

        state_event = EventData(
            event_category=EventCategory.STATE,
            event_type="Order.state_changed",
            entity_type="Order",
            entity_id=entity_id,
            state_from="draft",
            state_to="pending",
        )
        await event_store.emit(state_event)

        # Filter for change events only
        response = await client.get(
            f"/orders/{entity_id}/history", params={"category": "change"}
        )

        assert response.status_code == 200
        data = response.json()

        # All items should be change events
        for item in data["items"]:
            assert item["category"] == "change"

    async def test_filter_by_since(self, client: AsyncClient, db: AsyncSession) -> None:
        """Test filtering by since timestamp."""
        entity_id = uuid4()
        now = datetime.now(UTC)

        event_store = get_event_store()

        event = EventData(
            event_category=EventCategory.CHANGE,
            event_type="Order.field_changed",
            entity_type="Order",
            entity_id=entity_id,
            field_name="price",
            old_value=100,
            new_value=200,
        )
        await event_store.emit(event)

        # Query with since in the past should find events
        past = (now - timedelta(hours=1)).isoformat()
        response = await client.get(
            f"/orders/{entity_id}/history", params={"since": past}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) >= 1

        # Query with since in the future should find no events
        future = (now + timedelta(hours=1)).isoformat()
        response = await client.get(
            f"/orders/{entity_id}/history", params={"since": future}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 0

    async def test_pagination(self, client: AsyncClient, db: AsyncSession) -> None:
        """Test pagination of history events."""
        entity_id = uuid4()

        event_store = get_event_store()

        # Create multiple events
        for i in range(5):
            event = EventData(
                event_category=EventCategory.CHANGE,
                event_type="Order.field_changed",
                entity_type="Order",
                entity_id=entity_id,
                field_name=f"field_{i}",
                old_value=i,
                new_value=i + 1,
            )
            await event_store.emit(event)

        # Get first page
        response = await client.get(
            f"/orders/{entity_id}/history", params={"limit": 2, "offset": 0}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["limit"] == 2
        assert data["offset"] == 0

        # Get second page
        response = await client.get(
            f"/orders/{entity_id}/history", params={"limit": 2, "offset": 2}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["offset"] == 2

    async def test_invalid_category(self, client: AsyncClient) -> None:
        """Test error handling for invalid category."""
        entity_id = uuid4()

        response = await client.get(
            f"/orders/{entity_id}/history", params={"category": "invalid"}
        )

        assert response.status_code == 400
        data = response.json()
        assert "Invalid category" in data["detail"]

    async def test_different_entities_isolated(
        self, client: AsyncClient, db: AsyncSession
    ) -> None:
        """Test that history is isolated per entity."""
        entity_id_1 = uuid4()
        entity_id_2 = uuid4()

        event_store = get_event_store()

        # Create event for entity 1
        event1 = EventData(
            event_category=EventCategory.CHANGE,
            event_type="Order.field_changed",
            entity_type="Order",
            entity_id=entity_id_1,
            field_name="price",
            old_value=100,
            new_value=200,
        )
        await event_store.emit(event1)

        # Create event for entity 2
        event2 = EventData(
            event_category=EventCategory.CHANGE,
            event_type="Order.field_changed",
            entity_type="Order",
            entity_id=entity_id_2,
            field_name="quantity",
            old_value=5,
            new_value=10,
        )
        await event_store.emit(event2)

        # Query entity 1
        response = await client.get(f"/orders/{entity_id_1}/history")
        assert response.status_code == 200
        data = response.json()

        # Should only have entity 1's event
        for item in data["items"]:
            assert item["field_name"] == "price"

        # Query entity 2
        response = await client.get(f"/orders/{entity_id_2}/history")
        assert response.status_code == 200
        data = response.json()

        # Should only have entity 2's event
        for item in data["items"]:
            assert item["field_name"] == "quantity"


@pytest.mark.unit
class TestCapabilityOnlyChanges:
    """Test capability with only change tracking."""

    def test_router_with_changes_only(self) -> None:
        """Test router when only change tracking is enabled."""
        capability = HistoryCapability(track_changes=True, track_state=False)
        router = create_history_router("Order", capability)

        assert router is not None

    @pytest.mark.asyncio
    async def test_invalid_state_category_when_disabled(self) -> None:
        """Test that state category is invalid when state tracking is disabled."""
        capability = HistoryCapability(track_changes=True, track_state=False)

        app = FastAPI()

        async def test_get_db():
            yield None

        router = create_history_router(
            "Order",
            capability,
            db_dependency=test_get_db,
        )
        app.include_router(router, prefix="/orders/{entity_id}")

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            entity_id = uuid4()
            response = await client.get(
                f"/orders/{entity_id}/history", params={"category": "state"}
            )

            assert response.status_code == 400
            assert "Invalid category" in response.json()["detail"]


@pytest.mark.unit
class TestCapabilityOnlyState:
    """Test capability with only state tracking."""

    def test_router_with_state_only(self) -> None:
        """Test router when only state tracking is enabled."""
        capability = HistoryCapability(track_changes=False, track_state=True)
        router = create_history_router("Order", capability)

        assert router is not None

    @pytest.mark.asyncio
    async def test_invalid_change_category_when_disabled(self) -> None:
        """Test that change category is invalid when change tracking is disabled."""
        capability = HistoryCapability(track_changes=False, track_state=True)

        app = FastAPI()

        async def test_get_db():
            yield None

        router = create_history_router(
            "Order",
            capability,
            db_dependency=test_get_db,
        )
        app.include_router(router, prefix="/orders/{entity_id}")

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            entity_id = uuid4()
            response = await client.get(
                f"/orders/{entity_id}/history", params={"category": "change"}
            )

            assert response.status_code == 400
            assert "Invalid category" in response.json()["detail"]
