#!/usr/bin/env python3
"""Test script to demonstrate event tracking with state transitions."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from examples.finance_tracker.config.settings import settings

# Import from centralized features module - this ensures all models are registered
from examples.finance_tracker.features import Category, Transaction
from pattern_stack.atoms.shared.events.models import SystemEvent


async def main():
    """Test event tracking with state transitions."""
    print("🔧 Connecting to database...")
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # Get a pending transaction
        print("\n📊 Finding pending transactions...")
        result = await session.execute(
            select(Transaction).where(Transaction.state == "pending").limit(1)
        )
        txn = result.scalar_one_or_none()

        if not txn:
            print("❌ No pending transactions found")
            return

        print(f"✅ Found pending transaction: {txn.reference_number}")
        print(f"   Description: {txn.description}")
        print(f"   Amount: ${txn.amount}")
        print(f"   State: {txn.state}")
        print(f"   Has subcategory: {txn.subcategory_id is not None}")

        # Check if we can activate it
        if txn.subcategory_id is None:
            print("\n⚠️  Cannot activate - no subcategory assigned")
            print("   Adding a subcategory first...")

            # Get any category
            result = await session.execute(
                select(Category).where(Category.parent_id.isnot(None)).limit(1)
            )
            category = result.scalar_one_or_none()

            if category:
                txn.subcategory_id = category.id
                print(f"   Assigned category: {category.name}")
                await session.commit()
                await session.refresh(txn)

        # Perform state transition
        print(f"\n⚡ Transitioning from '{txn.state}' to 'active'...")
        old_state = txn.state
        txn.transition_to("active")

        print("   State transition method completed")

        # Commit the transaction
        await session.commit()
        await session.refresh(txn)

        print(f"✅ Transition complete: {old_state} → {txn.state}")

        # Give events time to persist (fire-and-forget async emission)
        print("\n⏳ Waiting for event persistence (3 seconds)...")
        await asyncio.sleep(3)

        # Query events
        print("\n📋 Querying system_events table...")
        result = await session.execute(
            select(SystemEvent).where(SystemEvent.entity_id == txn.id)
        )
        events = result.scalars().all()

        if events:
            print(f"\n🎉 Found {len(events)} event(s):")
            for event in events:
                print(f"\n   Event ID: {event.id}")
                print(f"   Category: {event.event_category}")
                print(f"   Type: {event.event_type}")
                print(f"   Entity: {event.entity_type} ({event.entity_id})")
                print(f"   State: {event.state_from} → {event.state_to}")
                print(f"   Timestamp: {event.timestamp}")
                if event.event_metadata:
                    print(f"   Metadata: {event.event_metadata}")
        else:
            print("❌ No events found in system_events table")
            print("\n🔍 Checking all events in table...")
            result = await session.execute(select(SystemEvent))
            all_events = result.scalars().all()
            print(f"   Total events in table: {len(all_events)}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
