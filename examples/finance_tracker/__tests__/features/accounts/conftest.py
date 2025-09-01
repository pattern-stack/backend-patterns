"""Test fixtures for account tests."""

from decimal import Decimal

import pytest

from examples.finance_tracker.features.accounts.models import Account
from examples.finance_tracker.features.accounts.schemas.input import AccountCreate
from examples.finance_tracker.features.households.models import Household

# Import database fixtures to make them available in this test module
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
    db,
    postgres_container,
)


@pytest.fixture
async def test_household(db):  # noqa: F811
    """Create a test household for account tests."""
    household = Household(
        display_name="Test Household",
    )
    db.add(household)
    await db.commit()
    await db.refresh(household)
    return household


@pytest.fixture
def sample_account_create(test_household) -> AccountCreate:
    """Create sample account creation data."""
    return AccountCreate(
        household_id=test_household.id,
        display_name="Test Checking Account",
        account_type="CHECKING",
        initial_balance=Decimal("1000.00"),
        description="A test checking account",
    )


@pytest.fixture
async def test_account(db, test_household):  # noqa: F811
    """Create a test account."""
    account = Account(
        household_id=test_household.id,
        display_name="Test Account",
        account_type="CHECKING",
        current_balance=Decimal("500.00"),
        available_balance=Decimal("500.00"),
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account


@pytest.fixture
async def savings_account(db, test_household):  # noqa: F811
    """Create a test savings account."""
    account = Account(
        household_id=test_household.id,
        display_name="Test Savings",
        account_type="SAVINGS",
        current_balance=Decimal("2500.00"),
        available_balance=Decimal("2500.00"),
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account


@pytest.fixture
async def frozen_account(db, test_household):  # noqa: F811
    """Create a frozen test account."""
    account = Account(
        household_id=test_household.id,
        display_name="Frozen Account",
        account_type="CHECKING",
        status="frozen",
        current_balance=Decimal("100.00"),
        available_balance=Decimal("0.00"),
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account


@pytest.fixture
async def closed_account(db, test_household):  # noqa: F811
    """Create a closed test account."""
    account = Account(
        household_id=test_household.id,
        display_name="Closed Account",
        account_type="CHECKING",
        status="closed",
        current_balance=Decimal("0.00"),
        available_balance=Decimal("0.00"),
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account
