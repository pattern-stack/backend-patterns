"""Integration tests for BasePattern change tracking with real database.

These tests validate change tracking functionality with actual PostgreSQL
database sessions and SQLAlchemy event triggers.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.events.factory import EventStoreConfig, get_event_store
from pattern_stack.atoms.events.models import SystemEvent
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.context import ContextManager
from pattern_stack.atoms.patterns.fields import Field


@pytest.mark.postgres
@pytest.mark.asyncio
class TestChangeTrackingIntegration:
    """Integration tests for change tracking with real database."""

    @pytest.fixture(autouse=True)
    async def setup_event_store(self):
        """Configure event store for database backend."""
        EventStoreConfig.backend = "database"
        yield
        # Reset after test
        EventStoreConfig.backend = "memory"

    @pytest.fixture
    async def test_pattern(self, db_session: AsyncSession):
        """Create a test pattern class."""

        class TestProduct(BasePattern):
            __tablename__ = f"test_products_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                entity = "product"
                track_changes = True
                track_changes_exclude = ["internal_code"]
                change_retention = "90d"

            name = Field(str, required=True)
            price = Field(Decimal, required=True)
            quantity = Field(int, default=0)
            internal_code = Field(str)

            def validate(self) -> None:
                if self.price < 0:
                    raise ValueError("Price cannot be negative")

        # Create table
        await db_session.execute(
            f"""
            CREATE TABLE {TestProduct.__tablename__} (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                name VARCHAR(255) NOT NULL,
                price DECIMAL(10, 2) NOT NULL,
                quantity INTEGER DEFAULT 0,
                internal_code VARCHAR(255),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db_session.commit()

        return TestProduct

    async def test_creation_tracking_with_db(
        self, db_session: AsyncSession, test_pattern
    ):
        """Test that entity creation is tracked in database."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create entity
            product = test_pattern()
            product.name = "Test Product"
            product.price = Decimal("29.99")
            product.quantity = 10

            db_session.add(product)
            await db_session.commit()

            # Query events from database
            result = await db_session.execute(
                select(SystemEvent).where(
                    SystemEvent.entity_id == product.id,
                    SystemEvent.event_type.like("%created"),
                )
            )
            events = result.scalars().all()

            assert len(events) == 1
            event = events[0]
            assert event.event_category == "change"
            assert event.entity_type == test_pattern.__name__
            assert event.user_id == user_id
            assert "fields" in event.event_metadata

    async def test_update_tracking_with_db(
        self, db_session: AsyncSession, test_pattern
    ):
        """Test that field updates are tracked in database."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create and update entity
            product = test_pattern()
            product.name = "Original Name"
            product.price = Decimal("19.99")

            db_session.add(product)
            await db_session.commit()

            # Update fields
            product.name = "Updated Name"
            product.price = Decimal("24.99")
            product.internal_code = "SECRET"  # Should not be tracked

            await db_session.commit()

            # Query change events
            result = await db_session.execute(
                select(SystemEvent).where(
                    SystemEvent.entity_id == product.id,
                    SystemEvent.field_name.isnot(None),
                )
            )
            events = result.scalars().all()

            # Should have events for name and price, not internal_code
            field_changes = {e.field_name for e in events}
            assert "name" in field_changes
            assert "price" in field_changes
            assert "internal_code" not in field_changes

            # Check specific change details
            name_event = next(e for e in events if e.field_name == "name")
            assert name_event.old_value == "Original Name"
            assert name_event.new_value == "Updated Name"
            assert name_event.user_id == user_id

    async def test_deletion_tracking_with_db(
        self, db_session: AsyncSession, test_pattern
    ):
        """Test that entity deletion is tracked in database."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create entity
            product = test_pattern()
            product.name = "To Delete"
            product.price = Decimal("9.99")

            db_session.add(product)
            await db_session.commit()

            product_id = product.id

            # Delete entity
            await db_session.delete(product)
            await db_session.commit()

            # Query deletion event
            result = await db_session.execute(
                select(SystemEvent).where(
                    SystemEvent.entity_id == product_id,
                    SystemEvent.event_type.like("%deleted"),
                )
            )
            events = result.scalars().all()

            assert len(events) == 1
            event = events[0]
            assert event.event_category == "change"
            assert event.user_id == user_id

    async def test_transaction_rollback(
        self, db_session: AsyncSession, test_pattern
    ):
        """Test that events are not emitted on transaction rollback."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            # Create entity
            product = test_pattern()
            product.name = "Rollback Test"
            product.price = Decimal("99.99")

            db_session.add(product)
            await db_session.commit()

            product_id = product.id

            # Start transaction that will be rolled back
            try:
                product.price = Decimal("-10.00")  # Invalid price
                product.validate()  # This will raise
                await db_session.commit()
            except ValueError:
                await db_session.rollback()

            # Check that no change event was recorded
            result = await db_session.execute(
                select(SystemEvent).where(
                    SystemEvent.entity_id == product_id,
                    SystemEvent.field_name == "price",
                )
            )
            price_changes = result.scalars().all()

            # Should not have recorded the invalid price change
            assert all(e.new_value != -10.00 for e in price_changes)

    async def test_bulk_operations(self, db_session: AsyncSession, test_pattern):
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
                db_session.add(product)

            await db_session.commit()

            # Update all products
            for product in products:
                product.price = product.price * Decimal("1.1")  # 10% increase

            await db_session.commit()

            # Query all events
            result = await db_session.execute(
                select(SystemEvent).where(
                    SystemEvent.entity_type == test_pattern.__name__
                )
            )
            events = result.scalars().all()

            # Should have creation and update events for all products
            assert len(events) >= 200  # At least 100 creates + 100 price updates

    async def test_concurrent_updates(self, db_session: AsyncSession, test_pattern):
        """Test change tracking with concurrent updates."""
        import asyncio

        product = test_pattern()
        product.name = "Concurrent Test"
        product.price = Decimal("50.00")
        product.quantity = 100

        db_session.add(product)
        await db_session.commit()

        async def update_price(user_id: uuid.UUID, new_price: Decimal):
            """Update product price in a separate context."""
            with ContextManager(user_id=user_id):
                # Fetch fresh instance
                result = await db_session.execute(
                    select(test_pattern).where(test_pattern.id == product.id)
                )
                p = result.scalar_one()
                p.price = new_price
                await db_session.commit()

        async def update_quantity(user_id: uuid.UUID, new_quantity: int):
            """Update product quantity in a separate context."""
            with ContextManager(user_id=user_id):
                # Fetch fresh instance
                result = await db_session.execute(
                    select(test_pattern).where(test_pattern.id == product.id)
                )
                p = result.scalar_one()
                p.quantity = new_quantity
                await db_session.commit()

        # Simulate concurrent updates from different users
        user1 = uuid.uuid4()
        user2 = uuid.uuid4()

        # Run updates concurrently
        await asyncio.gather(
            update_price(user1, Decimal("55.00")),
            update_quantity(user2, 90),
        )

        # Query events
        result = await db_session.execute(
            select(SystemEvent).where(
                SystemEvent.entity_id == product.id,
                SystemEvent.field_name.isnot(None),
            )
        )
        events = result.scalars().all()

        # Should have events from both users
        user_ids = {e.user_id for e in events}
        assert user1 in user_ids
        assert user2 in user_ids

        # Should have both field changes
        fields = {e.field_name for e in events}
        assert "price" in fields
        assert "quantity" in fields

    async def test_event_expiry(self, db_session: AsyncSession, test_pattern):
        """Test that event expiry is correctly set based on retention policy."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            product = test_pattern()
            product.name = "Expiry Test"
            product.price = Decimal("19.99")

            db_session.add(product)
            await db_session.commit()

            # Query creation event
            result = await db_session.execute(
                select(SystemEvent).where(
                    SystemEvent.entity_id == product.id,
                    SystemEvent.event_type.like("%created"),
                )
            )
            event = result.scalar_one()

            # Check expiry is set (90 days as per Pattern config)
            assert event.expires_at is not None
            days_until_expiry = (event.expires_at - datetime.now(UTC)).days
            assert 89 <= days_until_expiry <= 91  # Allow some tolerance

    async def test_query_methods_with_db(
        self, db_session: AsyncSession, test_pattern
    ):
        """Test query methods retrieve events from database correctly."""
        user_id = uuid.uuid4()

        with ContextManager(user_id=user_id):
            product = test_pattern()
            product.name = "Query Test"
            product.price = Decimal("10.00")

            db_session.add(product)
            await db_session.commit()

            # Make several price changes
            for new_price in [15.00, 20.00, 18.00]:
                product.price = Decimal(str(new_price))
                await db_session.commit()

            # Test get_changes
            changes = await product.get_changes(fields=["price"])
            assert len(changes) == 3
            assert all(e.field_name == "price" for e in changes)

            # Test get_field_history
            history = await product.get_field_history("price", limit=10)
            assert len(history) == 3
            # Verify prices in history (newest first)
            assert history[0]["new_value"] == 18.00
            assert history[-1]["new_value"] == 15.00

            # Test get_last_modified_fields
            last_modified = await product.get_last_modified_fields()
            assert "price" in last_modified
            assert isinstance(last_modified["price"], datetime)