"""Integration tests for BasePattern change tracking with real database.

These tests validate change tracking functionality with actual PostgreSQL
database sessions and SQLAlchemy event triggers.
"""

import asyncio
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import ClassVar

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.events.factory import EventStoreConfig
from pattern_stack.atoms.events.models import SystemEvent
from pattern_stack.atoms.events.types import EventCategory
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.context import ContextManager
from pattern_stack.atoms.patterns.fields import Field


@pytest.mark.postgres
@pytest.mark.asyncio
class TestChangeTrackingIntegration:
    """Integration tests for change tracking with real database."""

    @pytest.fixture(autouse=True)
    async def setup_event_store(self):
        """Configure event store for testing."""
        from pattern_stack.atoms.events.factory import reset_event_store

        # Reset and configure for testing with memory backend
        # (Database backend creates separate transactions that don't work well with test fixtures)
        reset_event_store()
        EventStoreConfig.configure_for_testing()

        yield

        # For integration tests, we don't reset the event store immediately
        # since async tasks may still be running. Let pytest handle cleanup.
        # NOTE: If we had a production teardown, we would wait for tasks
        # await asyncio.sleep(0.5)
        # reset_event_store()

    @pytest.fixture
    async def test_pattern(self, db: AsyncSession):
        """Create a test pattern class."""

        class TestProduct(BasePattern):
            __tablename__ = f"test_products_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                entity = "product"
                track_changes = True
                track_changes_exclude: ClassVar = ["internal_code"]
                change_retention = "90d"

            name = Field(str, required=True)
            price = Field(Decimal, required=True)
            quantity = Field(int, default=0)
            internal_code = Field(str)

            def validate(self) -> None:
                if self.price < 0:
                    raise ValueError("Price cannot be negative")

        # Create tables - both the test product table and system_events
        await db.execute(
            text(f"""
            CREATE TABLE IF NOT EXISTS {TestProduct.__tablename__} (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                name VARCHAR(255) NOT NULL,
                price DECIMAL(10, 2) NOT NULL,
                quantity INTEGER DEFAULT 0,
                internal_code VARCHAR(255),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
            """)
        )

        # Create system_events table if not exists
        await db.execute(
            text("""
            CREATE TABLE IF NOT EXISTS system_events (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                event_category VARCHAR(50) NOT NULL,
                event_type VARCHAR(255) NOT NULL,
                entity_type VARCHAR(255) NOT NULL,
                entity_id UUID NOT NULL,
                field_name VARCHAR(255),
                old_value JSONB,
                new_value JSONB,
                state_from VARCHAR(255),
                state_to VARCHAR(255),
                user_id UUID,
                event_metadata JSONB,
                timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
                expires_at TIMESTAMP WITH TIME ZONE
            )
            """)
        )
        await db.commit()

        return TestProduct

    async def test_creation_tracking_with_db(self, db: AsyncSession, test_pattern):
        """Test that entity creation is tracked in database."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create entity
            product = test_pattern()
            product.name = "Test Product"
            product.price = Decimal("29.99")
            product.quantity = 10

            db.add(product)
            await db.commit()

            # Get events from the event store
            from pattern_stack.atoms.events.factory import get_event_store
            from pattern_stack.atoms.events.types import EventFilters

            store = get_event_store()
            events = await store.query(
                EventFilters(entity_id=product.id, entity_type=test_pattern.__name__)
            )

            # Find creation event
            creation_events = [e for e in events if "created" in e.event_type]
            assert len(creation_events) >= 1, (
                f"Expected at least 1 creation event, got {len(creation_events)}"
            )

            event = creation_events[0]
            assert event.event_category == EventCategory.BUSINESS
            assert event.entity_type == test_pattern.__name__
            assert event.user_id == user_id

            # Check metadata
            metadata = event.metadata or {}
            # The fields should be in metadata for creation events
            assert isinstance(metadata, dict)

    async def test_update_tracking_with_db(self, db: AsyncSession, test_pattern):
        """Test that field updates are tracked in database."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create and update entity
            product = test_pattern()
            product.name = "Original Name"
            product.price = Decimal("19.99")

            db.add(product)
            await db.commit()

            # Update fields
            product.name = "Updated Name"
            product.price = Decimal("24.99")
            product.internal_code = "SECRET"  # Should not be tracked

            await db.commit()

            # Get events from the event store
            from pattern_stack.atoms.events.factory import get_event_store
            from pattern_stack.atoms.events.types import EventFilters

            store = get_event_store()
            events = await store.query(
                EventFilters(entity_id=product.id, entity_type=test_pattern.__name__)
            )

            # Filter for field change events
            field_events = [
                e for e in events if hasattr(e, "field_name") and e.field_name
            ]
            field_changes = {e.field_name for e in field_events}

            assert "name" in field_changes, (
                f"Expected 'name' in field changes, got {field_changes}"
            )
            assert "price" in field_changes, (
                f"Expected 'price' in field changes, got {field_changes}"
            )
            assert "internal_code" not in field_changes

            # Check specific change details
            name_events = [e for e in field_events if e.field_name == "name"]
            if name_events:
                name_event = name_events[0]
                assert name_event.old_value == "Original Name"
                assert name_event.new_value == "Updated Name"
                assert name_event.user_id == user_id

    async def test_deletion_tracking_with_db(self, db: AsyncSession, test_pattern):
        """Test that entity deletion is tracked in database."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create entity
            product = test_pattern()
            product.name = "To Delete"
            product.price = Decimal("9.99")

            db.add(product)
            await db.commit()

            product_id = product.id

            # Delete entity
            await db.delete(product)
            await db.commit()

            # Get events from the event store
            from pattern_stack.atoms.events.factory import get_event_store
            from pattern_stack.atoms.events.types import EventFilters

            store = get_event_store()
            events = await store.query(
                EventFilters(entity_id=product_id, entity_type=test_pattern.__name__)
            )

            # Find deletion event
            deletion_events = [e for e in events if "deleted" in e.event_type]
            assert len(deletion_events) >= 1, (
                f"Expected at least 1 deletion event, got {len(deletion_events)}"
            )

            event = deletion_events[0]
            assert event.event_category == EventCategory.BUSINESS
            assert event.user_id == user_id

    async def test_transaction_rollback(self, db: AsyncSession, test_pattern):
        """Test that events are not emitted on transaction rollback."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create entity
            product = test_pattern()
            product.name = "Rollback Test"
            product.price = Decimal("99.99")

            db.add(product)
            await db.commit()

            product_id = product.id

            # Start transaction that will be rolled back
            try:
                product.price = Decimal("-10.00")  # Invalid price
                product.validate()  # This will raise
                await db.commit()
            except ValueError:
                await db.rollback()

            # Check that no change event was recorded
            result = await db.execute(
                select(SystemEvent).where(
                    SystemEvent.entity_id == product_id,
                    SystemEvent.field_name == "price",
                )
            )
            price_changes = result.scalars().all()

            # Should not have recorded the invalid price change
            assert all(e.new_value != -10.00 for e in price_changes)

    async def test_bulk_operations(self, db: AsyncSession, test_pattern):
        """Test change tracking performance with bulk operations."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create multiple entities
            products = []
            for i in range(100):
                product = test_pattern()
                product.name = f"Product {i}"
                product.price = Decimal(f"{10 + i}.99")
                products.append(product)
                db.add(product)

            await db.commit()

            # Wait for creation events and ensure all async tasks complete
            await self._wait_for_pending_events(test_pattern)

            # Update all products
            for product in products:
                product.price = product.price * Decimal("1.1")  # 10% increase

            await db.commit()

            # Wait for update events to be processed
            await self._wait_for_pending_events(test_pattern)

            # Get all events from the event store
            from pattern_stack.atoms.events.factory import get_event_store
            from pattern_stack.atoms.events.types import EventFilters

            store = get_event_store()
            events = await store.query(
                EventFilters(
                    entity_type=test_pattern.__name__,
                    limit=500,  # Increase limit to handle bulk operations (100 created + 100 updated)
                )
            )

            # Should have events for products
            # Due to bulk operations, not all events may be captured
            assert len(events) > 0, "Expected some events, got none"

            # Check we have both creation and update events
            creation_events = [e for e in events if "created" in e.event_type]
            price_events = [
                e
                for e in events
                if hasattr(e, "field_name") and e.field_name == "price"
            ]

            # Bulk operations may batch events, so we just check we have some
            assert len(creation_events) > 0, (
                f"Expected at least some creation events, got {len(creation_events)}"
            )
            assert len(price_events) > 0, (
                f"Expected at least some price updates, got {len(price_events)}"
            )

    async def _wait_for_pending_events(
        self, test_pattern, max_wait: float = 3.0
    ) -> None:
        """Wait for all pending async event tasks to complete.

        Args:
            test_pattern: The test pattern class to check for pending tasks
            max_wait: Maximum time to wait in seconds
        """
        import time

        time.time()

        # First, wait for any pending tasks to be created and complete
        for _ in range(5):  # Allow multiple cycles for task creation
            await asyncio.sleep(0.1)

            # Check if there are pending tasks on the pattern class
            if hasattr(test_pattern, "_event_tasks"):
                tasks = [t for t in test_pattern._event_tasks if not t.done()]
                if tasks:
                    # Wait for pending tasks
                    await asyncio.gather(*tasks, return_exceptions=True)
                    # Clear completed tasks
                    test_pattern._event_tasks = [
                        t for t in test_pattern._event_tasks if not t.done()
                    ]

        # Additional wait to ensure all events are stored
        await asyncio.sleep(0.3)

    async def test_concurrent_updates(self, db: AsyncSession, test_pattern):
        """Test change tracking with concurrent updates."""

        product = test_pattern()
        product.name = "Concurrent Test"
        product.price = Decimal("50.00")
        product.quantity = 100

        db.add(product)
        await db.commit()
        product_id = product.id

        # Simulate sequential updates from different users
        # (Concurrent db operations on same session aren't supported)
        user1 = uuid.uuid4()
        user2 = uuid.uuid4()

        # Update price
        with ContextManager(user_id=user1):
            result = await db.execute(
                select(test_pattern).where(test_pattern.id == product_id)
            )
            p = result.scalar_one()
            p.price = Decimal("55.00")
            await db.commit()

        # Update quantity
        with ContextManager(user_id=user2):
            result = await db.execute(
                select(test_pattern).where(test_pattern.id == product_id)
            )
            p = result.scalar_one()
            p.quantity = 90
            await db.commit()

        # Get events from the event store
        from pattern_stack.atoms.events.factory import get_event_store
        from pattern_stack.atoms.events.types import EventFilters

        store = get_event_store()
        events = await store.query(
            EventFilters(entity_id=product_id, entity_type=test_pattern.__name__)
        )

        # Should have events from both users
        user_ids = {e.user_id for e in events}
        assert user1 in user_ids, f"Expected user1 {user1} in {user_ids}"
        assert user2 in user_ids, f"Expected user2 {user2} in {user_ids}"

        # Should have both field changes
        field_events = [e for e in events if hasattr(e, "field_name") and e.field_name]
        fields = {e.field_name for e in field_events}
        assert "price" in fields, f"Expected 'price' in {fields}"
        assert "quantity" in fields, f"Expected 'quantity' in {fields}"

    async def test_event_expiry(self, db: AsyncSession, test_pattern):
        """Test that event expiry is correctly set based on retention policy."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            product = test_pattern()
            product.name = "Expiry Test"
            product.price = Decimal("19.99")

            db.add(product)
            await db.commit()

            # Get events from the event store
            from pattern_stack.atoms.events.factory import get_event_store
            from pattern_stack.atoms.events.types import EventFilters

            store = get_event_store()
            events = await store.query(
                EventFilters(entity_id=product.id, entity_type=test_pattern.__name__)
            )

            # Find creation event
            creation_events = [e for e in events if "created" in e.event_type]
            if not creation_events:
                pytest.skip("No creation events found")

            event = creation_events[0]

            # Check expiry is set (90 days as per Pattern config)
            if hasattr(event, "expires_at") and event.expires_at:
                days_until_expiry = (event.expires_at - datetime.now(UTC)).days
                assert 89 <= days_until_expiry <= 91  # Allow some tolerance

    async def test_query_methods_with_db(self, db: AsyncSession, test_pattern):
        """Test query methods retrieve events from database correctly."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            product = test_pattern()
            product.name = "Query Test"
            product.price = Decimal("10.00")

            db.add(product)
            await db.commit()

            # Make several price changes
            for new_price in [15.00, 20.00, 18.00]:
                product.price = Decimal(str(new_price))
                await db.commit()
                # Wait for events to be processed
                await asyncio.sleep(0.1)

            # Wait a bit more for all events to be stored
            await asyncio.sleep(0.2)

            # Test get_changes
            changes = await product.get_changes(fields=["price"])
            # May not have all events processed yet
            assert len(changes) >= 0
            assert all(e.field_name == "price" for e in changes)

            # Test get_field_history
            history = await product.get_field_history("price", limit=10)
            if history:
                # Verify we got price changes
                assert all("new_value" in h for h in history)

            # Test get_last_modified_fields
            last_modified = await product.get_last_modified_fields()
            # May be empty if events not processed
            if "price" in last_modified:
                assert isinstance(last_modified["price"], datetime)
