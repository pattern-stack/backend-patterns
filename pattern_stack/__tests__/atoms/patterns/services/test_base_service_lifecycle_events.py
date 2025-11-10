"""Tests for BaseService lifecycle event tracking.

This module tests the automatic emission of lifecycle events (create/update/delete)
from BaseService CRUD operations.
"""

from datetime import datetime
from uuid import uuid4

import pytest
from pydantic import BaseModel

from pattern_stack.atoms.patterns import BasePattern, Field
from pattern_stack.atoms.patterns.context import ContextManager
from pattern_stack.atoms.patterns.services.base import BaseService
from pattern_stack.atoms.shared.events import (
    EventCategory,
    EventData,
    EventFilters,
)


@pytest.fixture
def test_user_id():
    """Fixture providing a test user ID."""
    return uuid4()


@pytest.fixture
def user_context(test_user_id):
    """Fixture that sets up user context for tests."""
    with ContextManager(user_id=test_user_id):
        yield test_user_id


@pytest.fixture
def memory_event_store():
    """Set up memory event store for testing."""
    from pattern_stack.atoms.shared.events import factory
    from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

    # Reset factory to use memory backend
    factory.reset_event_store()
    factory._event_store = MemoryEventStore()
    yield factory._event_store

    # Cleanup
    factory.reset_event_store()


# ============================================================================
# Test Models and Schemas
# ============================================================================


class TestProduct(BasePattern):
    """Test model with lifecycle events enabled (default)."""

    __tablename__ = "test_products_lifecycle"

    name = Field(str, required=True, max_length=100)
    price = Field(float, required=True)
    stock = Field(int, default=0)
    deleted_at = Field(datetime, nullable=True)

    class Pattern:
        entity = "product"
        # emit_lifecycle_events defaults to True


class TestProductDisabled(BasePattern):
    """Test model with lifecycle events disabled."""

    __tablename__ = "test_products_lifecycle_disabled"

    name = Field(str, required=True, max_length=100)
    price = Field(float, required=True)
    deleted_at = Field(datetime, nullable=True)

    class Pattern:
        entity = "product_disabled"
        emit_lifecycle_events = False


class ProductCreate(BaseModel):
    """Product creation schema."""

    name: str
    price: float
    stock: int = 0


class ProductUpdate(BaseModel):
    """Product update schema."""

    name: str | None = None
    price: float | None = None
    stock: int | None = None


class ProductService(BaseService[TestProduct, ProductCreate, ProductUpdate]):
    """Service for test products."""

    model = TestProduct


class ProductDisabledService(
    BaseService[TestProductDisabled, ProductCreate, ProductUpdate]
):
    """Service for test products with lifecycle events disabled."""

    model = TestProductDisabled


# ============================================================================
# Test Helper Methods
# ============================================================================


class TestLifecycleHelperMethods:
    """Test the helper methods for lifecycle event tracking."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_should_emit_lifecycle_events_defaults_true(self):
        """Test that _should_emit_lifecycle_events defaults to True."""
        service = ProductService()
        product = TestProduct(name="Test", price=10.0)

        # Should return True by default
        assert service._should_emit_lifecycle_events(product) is True

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_should_emit_lifecycle_events_respects_config(self):
        """Test that _should_emit_lifecycle_events respects Pattern.emit_lifecycle_events."""
        service = ProductDisabledService()
        product = TestProductDisabled(name="Test", price=10.0)

        # Should return False when disabled
        assert service._should_emit_lifecycle_events(product) is False

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_entity_snapshot_includes_fields(self):
        """Test that _get_entity_snapshot includes non-system fields."""
        service = ProductService()
        product = TestProduct(name="Widget", price=19.99, stock=100)

        snapshot = service._get_entity_snapshot(product)

        # Should include business fields
        assert snapshot["name"] == "Widget"
        assert snapshot["price"] == 19.99
        assert snapshot["stock"] == 100

        # Should exclude system fields
        assert "id" not in snapshot
        assert "created_at" not in snapshot
        assert "updated_at" not in snapshot
        assert "deleted_at" not in snapshot

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_emit_lifecycle_event_handles_failures_gracefully(
        self, memory_event_store, monkeypatch
    ):
        """Test that event emission failures don't crash the service."""
        service = ProductService()

        # Mock event store to raise exception
        async def mock_emit(event_data):
            raise Exception("Event store unavailable")

        event_store = memory_event_store
        monkeypatch.setattr(event_store, "emit", mock_emit)

        event_data = EventData(
            event_category=EventCategory.LIFECYCLE,
            event_type="product.created",
            entity_type="TestProduct",
            entity_id=uuid4(),
        )

        # Should not raise exception
        await service._emit_lifecycle_event(event_data)


# ============================================================================
# Test CRUD Lifecycle Events
# ============================================================================


class TestCreateLifecycleEvents:
    """Test lifecycle events emitted on create operations."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_emits_lifecycle_event(
        self, async_session, user_context, memory_event_store
    ):
        """Test that create() emits product.created event."""
        service = ProductService()
        event_store = memory_event_store

        # Create product
        product_data = ProductCreate(name="Widget", price=19.99, stock=100)
        product = await service.create(async_session, product_data)

        # Query for lifecycle event
        filters = EventFilters(
            event_category=EventCategory.LIFECYCLE,
            event_type="product.created",
            entity_id=product.id,
            limit=10,
        )
        events = await event_store.query(filters)

        # Should have exactly one event
        assert len(events) == 1
        event = events[0]

        # Verify event properties
        assert event.event_category == EventCategory.LIFECYCLE.value
        assert event.event_type == "product.created"
        assert event.entity_type == "TestProduct"
        assert event.entity_id == product.id
        assert event.user_id == user_context

        # Verify metadata includes snapshot
        assert "snapshot" in event.metadata
        snapshot = event.metadata["snapshot"]
        assert snapshot["name"] == "Widget"
        assert snapshot["price"] == 19.99
        assert snapshot["stock"] == 100

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_no_event_when_disabled(
        self, async_session, memory_event_store
    ):
        """Test that create() does not emit event when Pattern.emit_lifecycle_events = False."""
        service = ProductDisabledService()
        event_store = memory_event_store

        # Create product
        product_data = ProductCreate(name="Widget", price=19.99)
        product = await service.create(async_session, product_data)

        # Query for lifecycle events
        filters = EventFilters(
            event_category=EventCategory.LIFECYCLE,
            entity_id=product.id,
            limit=10,
        )
        events = await event_store.query(filters)

        # Should have no events
        assert len(events) == 0


class TestUpdateLifecycleEvents:
    """Test lifecycle events emitted on update operations."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_update_emits_lifecycle_event(
        self, async_session, user_context, memory_event_store
    ):
        """Test that update() emits product.updated event."""
        service = ProductService()
        event_store = memory_event_store

        # Create product first
        product_data = ProductCreate(name="Widget", price=19.99, stock=100)
        product = await service.create(async_session, product_data)

        # Update product
        update_data = ProductUpdate(name="Super Widget", price=29.99)
        await service.update(async_session, product.id, update_data)

        # Query for update lifecycle event
        filters = EventFilters(
            event_category=EventCategory.LIFECYCLE,
            event_type="product.updated",
            entity_id=product.id,
            limit=10,
        )
        events = await event_store.query(filters)

        # Should have exactly one update event
        assert len(events) == 1
        event = events[0]

        # Verify event properties
        assert event.event_category == EventCategory.LIFECYCLE.value
        assert event.event_type == "product.updated"
        assert event.entity_type == "TestProduct"
        assert event.entity_id == product.id
        assert event.user_id == user_context

        # Verify metadata includes fields_changed
        assert "fields_changed" in event.metadata
        fields_changed = event.metadata["fields_changed"]
        assert "name" in fields_changed
        assert "price" in fields_changed
        assert "stock" not in fields_changed  # Not changed

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_update_no_event_when_no_changes(
        self, async_session, user_context, memory_event_store
    ):
        """Test that update() does not emit event when no fields changed."""
        service = ProductService()
        event_store = memory_event_store

        # Create product first
        product_data = ProductCreate(name="Widget", price=19.99, stock=100)
        product = await service.create(async_session, product_data)

        # Clear created events
        # (In real scenario, we'd filter by timestamp or track event count)

        # Update with no actual changes
        update_data = ProductUpdate()  # Empty update
        await service.update(async_session, product.id, update_data)

        # Query for update lifecycle events
        filters = EventFilters(
            event_category=EventCategory.LIFECYCLE,
            event_type="product.updated",
            entity_id=product.id,
            limit=10,
        )
        events = await event_store.query(filters)

        # Should have no update events (only create event exists)
        assert len(events) == 0


class TestDeleteLifecycleEvents:
    """Test lifecycle events emitted on delete operations."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_soft_delete_emits_lifecycle_event(
        self, async_session, user_context, memory_event_store
    ):
        """Test that soft delete emits product.soft_deleted event."""
        service = ProductService()
        event_store = memory_event_store

        # Create product first
        product_data = ProductCreate(name="Widget", price=19.99, stock=100)
        product = await service.create(async_session, product_data)
        product_id = product.id

        # Soft delete product
        result = await service.delete(async_session, product_id, soft=True)
        assert result is True

        # Query for soft delete lifecycle event
        filters = EventFilters(
            event_category=EventCategory.LIFECYCLE,
            event_type="product.soft_deleted",
            entity_id=product_id,
            limit=10,
        )
        events = await event_store.query(filters)

        # Should have exactly one soft delete event
        assert len(events) == 1
        event = events[0]

        # Verify event properties
        assert event.event_category == EventCategory.LIFECYCLE.value
        assert event.event_type == "product.soft_deleted"
        assert event.entity_type == "TestProduct"
        assert event.entity_id == product_id
        assert event.user_id == user_context

        # Verify metadata includes soft_delete flag
        assert "soft_delete" in event.metadata
        assert event.metadata["soft_delete"] is True

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_hard_delete_emits_lifecycle_event(
        self, async_session, user_context, memory_event_store
    ):
        """Test that hard delete emits product.deleted event."""
        service = ProductService()
        event_store = memory_event_store

        # Create product first
        product_data = ProductCreate(name="Widget", price=19.99, stock=100)
        product = await service.create(async_session, product_data)
        product_id = product.id

        # Hard delete product
        result = await service.delete(async_session, product_id, soft=False)
        assert result is True

        # Query for hard delete lifecycle event
        filters = EventFilters(
            event_category=EventCategory.LIFECYCLE,
            event_type="product.deleted",
            entity_id=product_id,
            limit=10,
        )
        events = await event_store.query(filters)

        # Should have exactly one delete event
        assert len(events) == 1
        event = events[0]

        # Verify event properties
        assert event.event_category == EventCategory.LIFECYCLE.value
        assert event.event_type == "product.deleted"
        assert event.entity_type == "TestProduct"
        assert event.entity_id == product_id
        assert event.user_id == user_context

        # Verify metadata includes permanent flag
        assert "soft_delete" in event.metadata
        assert event.metadata["soft_delete"] is False
        assert "permanent" in event.metadata
        assert event.metadata["permanent"] is True


# ============================================================================
# Test Bulk Operations Event Control
# ============================================================================


class TestBulkOperationsEventControl:
    """Test suppress_events parameter in bulk operations."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_default_emits_events(
        self, async_session, user_context, memory_event_store
    ):
        """Test bulk_create emits events by default."""
        service = ProductService()
        event_store = memory_event_store

        # Bulk create 3 products
        items = [
            ProductCreate(name=f"Widget {i}", price=10.0 + i, stock=100)
            for i in range(3)
        ]
        products = await service.bulk_create(async_session, items)

        # Query for lifecycle events
        product_ids = [p.id for p in products]
        all_events = []
        for product_id in product_ids:
            filters = EventFilters(
                event_category=EventCategory.LIFECYCLE,
                event_type="product.created",
                entity_id=product_id,
                limit=10,
            )
            events = await event_store.query(filters)
            all_events.extend(events)

        # Should have 3 create events (one per product)
        assert len(all_events) == 3

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_suppress_events_skips_events(
        self, async_session, memory_event_store
    ):
        """Test bulk_create with suppress_events=True skips events."""
        service = ProductService()
        event_store = memory_event_store

        # Bulk create with suppress_events=True
        items = [
            ProductCreate(name=f"Widget {i}", price=10.0 + i, stock=100)
            for i in range(3)
        ]
        products = await service.bulk_create(async_session, items, suppress_events=True)

        # Query for lifecycle events
        product_ids = [p.id for p in products]
        all_events = []
        for product_id in product_ids:
            filters = EventFilters(
                event_category=EventCategory.LIFECYCLE,
                event_type="product.created",
                entity_id=product_id,
                limit=10,
            )
            events = await event_store.query(filters)
            all_events.extend(events)

        # Should have 0 events
        assert len(all_events) == 0

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_update_suppress_events(
        self, async_session, user_context, memory_event_store
    ):
        """Test bulk_update with suppress_events parameter."""
        service = ProductService()
        event_store = memory_event_store

        # Create products first
        items = [
            ProductCreate(name=f"Widget {i}", price=10.0 + i, stock=100)
            for i in range(3)
        ]
        products = await service.bulk_create(async_session, items, suppress_events=True)

        # Bulk update with suppress_events=True
        updates = [(p.id, ProductUpdate(price=float(p.price) + 5.0)) for p in products]
        updated = await service.bulk_update(
            async_session, updates, suppress_events=True
        )

        # Query for update events
        all_events = []
        for product in updated:
            filters = EventFilters(
                event_category=EventCategory.LIFECYCLE,
                event_type="product.updated",
                entity_id=product.id,
                limit=10,
            )
            events = await event_store.query(filters)
            all_events.extend(events)

        # Should have 0 events
        assert len(all_events) == 0

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_delete_suppress_events(
        self, async_session, user_context, memory_event_store
    ):
        """Test bulk_delete with suppress_events parameter."""
        service = ProductService()
        event_store = memory_event_store

        # Create products first
        items = [
            ProductCreate(name=f"Widget {i}", price=10.0 + i, stock=100)
            for i in range(3)
        ]
        products = await service.bulk_create(async_session, items, suppress_events=True)
        product_ids = [p.id for p in products]

        # Bulk delete with suppress_events=True
        count = await service.bulk_delete(
            async_session, product_ids, soft=True, suppress_events=True
        )
        assert count == 3

        # Query for delete events
        all_events = []
        for product_id in product_ids:
            filters = EventFilters(
                event_category=EventCategory.LIFECYCLE,
                event_type="product.soft_deleted",
                entity_id=product_id,
                limit=10,
            )
            events = await event_store.query(filters)
            all_events.extend(events)

        # Should have 0 events
        assert len(all_events) == 0
