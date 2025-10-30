#!/usr/bin/env python3
"""Reset the database and optionally reseed with demo data.

Usage:
    python scripts/reset_db.py [--no-seed] [--yes]
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine

from examples.finance_tracker.config.settings import settings

# Import all models to register with SQLAlchemy metadata (MUST be before drop/create)
from examples.finance_tracker.features import (  # noqa: F401
    Account,
    Category,
    FinanceUser,
    Household,
    Transaction,
    UserAccount,
    UserHousehold,
)
from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.shared.events.models import SystemEvent  # noqa: F401


async def reset_database(seed_data: bool = True):
    """Drop all tables, recreate schema, and optionally seed data."""
    print("\n" + "=" * 70)
    print("🔧 Database Reset Utility")
    print("=" * 70)
    print(f"📊 Database: {settings.DATABASE_URL.split('@')[-1]}")
    print(f"🌱 Seed Data: {'YES' if seed_data else 'NO'}")
    print("=" * 70)

    engine = create_async_engine(settings.DATABASE_URL, echo=False)

    try:
        # Drop all tables
        print("\n🗑️  Dropping all tables...")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        print("✅ All tables dropped")

        # Create all tables
        print("\n🏗️  Creating schema...")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("✅ Schema created successfully")

        # Seed data if requested
        if seed_data:
            print("\n🌱 Seeding demo data...")
            await seed_demo_data()
            print("✅ Demo data seeded successfully")

        print("\n" + "=" * 70)
        print("🎉 Database reset complete!")
        print("=" * 70)

    finally:
        await engine.dispose()


async def seed_demo_data():
    """Seed the database with demo data using the demo_rich module."""
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.orm import sessionmaker

    from examples.finance_tracker.demo_rich import (
        create_demo_accounts,
        create_demo_categories,
        create_demo_household,
        create_demo_transactions,
        create_demo_users,
        create_user_account_relationships,
        create_user_household_relationships,
    )

    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # Set global session for demo functions
        import examples.finance_tracker.demo_rich as demo_rich

        demo_rich.session = session

        # Create household
        print("   Creating household...")
        household = await create_demo_household()

        # Create users
        print("   Creating users...")
        users = await create_demo_users(household)

        # Create accounts
        print("   Creating accounts...")
        accounts = await create_demo_accounts(household)

        # Create categories
        print("   Creating categories...")
        categories = await create_demo_categories(household)

        # Create transactions
        print("   Creating transactions...")
        transactions = await create_demo_transactions(accounts, categories)

        # Create relationships
        print("   Creating user-household relationships...")
        user_households = await create_user_household_relationships(users, household)

        print("   Creating user-account relationships...")
        user_accounts = await create_user_account_relationships(users, accounts)

        # Accept household memberships (state transitions)
        print("   Activating household memberships...")
        for uh in user_households:
            if uh.state == "invited":
                uh.transition_to("active")

        # Activate categorized transactions
        print("   Activating categorized transactions...")
        for txn in transactions:
            if txn.is_pending and txn.subcategory_id:
                txn.transition_to("active")

        # Commit everything
        print("   Committing to database...")
        await session.commit()

        print("\n   📊 Created:")
        print("      • 1 Household")
        print(f"      • {len(users)} Users")
        print(f"      • {len(accounts)} Accounts")
        print(f"      • {len(categories)} Categories")
        print(f"      • {len(transactions)} Transactions")
        print(f"      • {len(user_households)} User-Household relationships")
        print(f"      • {len(user_accounts)} User-Account relationships")

    await engine.dispose()

    # Wait for events to persist
    print("\n   ⏳ Waiting for event persistence...")
    await asyncio.sleep(3)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Reset database and optionally seed data"
    )
    parser.add_argument(
        "--no-seed",
        action="store_true",
        help="Skip seeding demo data after reset",
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip confirmation prompt",
    )

    args = parser.parse_args()

    # Confirmation prompt
    if not args.yes:
        print("\n⚠️  WARNING: This will DELETE ALL DATA in the database!")
        print(f"Database: {settings.DATABASE_URL.split('@')[-1]}")
        response = input("\nAre you sure you want to continue? (yes/no): ")
        if response.lower() not in ["yes", "y"]:
            print("❌ Operation cancelled")
            sys.exit(0)

    # Run the reset
    asyncio.run(reset_database(seed_data=not args.no_seed))


if __name__ == "__main__":
    main()
