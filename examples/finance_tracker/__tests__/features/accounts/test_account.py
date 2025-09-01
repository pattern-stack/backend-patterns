"""Comprehensive tests for Account entity and service.

Tests cover ActorPattern functionality, business logic, and service operations.
"""

from decimal import Decimal
from uuid import uuid4

import pytest

from examples.finance_tracker.features.accounts.models import Account
from examples.finance_tracker.features.accounts.schemas.input import (
    AccountCreate,
    AccountUpdate,
)
from examples.finance_tracker.features.accounts.service import AccountService


class TestAccountModel:
    """Test Account model functionality."""

    @pytest.mark.unit
    def test_account_inherits_actorpattern(self):
        """Account should inherit from ActorPattern."""
        from pattern_stack.atoms.patterns import ActorPattern

        assert issubclass(Account, ActorPattern)

    @pytest.mark.unit
    def test_account_has_required_attributes(self):
        """Account should have all required database columns."""
        # Core ActorPattern attributes
        assert hasattr(Account, "id")
        assert hasattr(Account, "reference_number")
        assert hasattr(Account, "display_name")
        assert hasattr(Account, "actor_type")
        assert hasattr(Account, "created_at")
        assert hasattr(Account, "updated_at")

        # Account-specific attributes
        assert hasattr(Account, "household_id")
        assert hasattr(Account, "account_type")
        assert hasattr(Account, "status")
        assert hasattr(Account, "current_balance")
        assert hasattr(Account, "available_balance")
        assert hasattr(Account, "source_debits_are_positive")

    @pytest.mark.unit
    def test_account_init_sets_actor_type(self, test_household):
        """Account initialization should force actor_type to 'account'."""
        account = Account(
            household_id=test_household.id,
            display_name="Test Account",
            account_type="CHECKING",
        )

        assert account.actor_type == "account"
        assert account.display_name == "Test Account"

    @pytest.mark.unit
    def test_account_init_sets_available_balance(self, test_household):
        """Account should set available_balance to current_balance if not provided."""
        account = Account(
            household_id=test_household.id,
            display_name="Test Account",
            account_type="CHECKING",
            current_balance=Decimal("1500.00"),
        )

        assert account.current_balance == Decimal("1500.00")
        assert account.available_balance == Decimal("1500.00")

    @pytest.mark.unit
    def test_account_status_properties(self, test_household):
        """Account status properties should work correctly."""
        # Active account
        active_account = Account(
            household_id=test_household.id,
            display_name="Active Account",
            account_type="CHECKING",
            status="active",
        )
        assert active_account.is_active is True
        assert active_account.is_frozen is False
        assert active_account.is_closed is False
        assert active_account.can_transact() is True

        # Frozen account
        frozen_account = Account(
            household_id=test_household.id,
            display_name="Frozen Account",
            account_type="CHECKING",
            status="frozen",
        )
        assert frozen_account.is_active is False
        assert frozen_account.is_frozen is True
        assert frozen_account.is_closed is False
        assert frozen_account.can_transact() is False

        # Closed account
        closed_account = Account(
            household_id=test_household.id,
            display_name="Closed Account",
            account_type="CHECKING",
            status="closed",
        )
        assert closed_account.is_active is False
        assert closed_account.is_frozen is False
        assert closed_account.is_closed is True
        assert closed_account.can_transact() is False

    @pytest.mark.unit
    def test_reference_number_generation(self, test_household):
        """Account should generate reference numbers with ACCT prefix."""
        account = Account(
            household_id=test_household.id,
            display_name="Test Account",
            account_type="CHECKING",
        )

        assert account.reference_number.startswith("ACCT-")
        # Should include year in reference
        import datetime

        current_year = datetime.datetime.now(datetime.UTC).year
        assert str(current_year) in account.reference_number


class TestAccountService:
    """Test AccountService functionality."""

    @pytest.mark.integration
    async def test_create_account(self, db, sample_account_create):
        """Service should create account successfully."""
        service = AccountService()

        account = await service.create(db, sample_account_create)

        assert account.id is not None
        assert account.household_id == sample_account_create.household_id
        assert account.display_name == sample_account_create.display_name
        assert account.account_type == sample_account_create.account_type
        assert account.status == "active"  # Default status
        assert account.actor_type == "account"
        assert account.reference_number.startswith("ACCT-")

    @pytest.mark.integration
    async def test_create_with_initial_balance(self, db, sample_account_create):
        """Service should create account with initial balance."""
        service = AccountService()
        initial_balance = Decimal("2500.00")

        account = await service.create_with_initial_balance(
            db, sample_account_create, initial_balance
        )

        assert account.current_balance == initial_balance
        assert account.available_balance == initial_balance

    @pytest.mark.integration
    async def test_freeze_account(self, db, test_account):
        """Service should freeze account correctly."""
        service = AccountService()
        reason = "Suspicious activity detected"

        frozen_account = await service.freeze_account(db, test_account.id, reason)

        assert frozen_account.status == "frozen"
        assert frozen_account.available_balance == Decimal("0.00")
        assert frozen_account.profile_data["freeze_reason"] == reason

    @pytest.mark.integration
    async def test_freeze_already_frozen_account_fails(self, db, frozen_account):
        """Service should not allow freezing already frozen account."""
        service = AccountService()

        with pytest.raises(
            ValueError, match="Cannot freeze account that is already frozen"
        ):
            await service.freeze_account(db, frozen_account.id)

    @pytest.mark.integration
    async def test_unfreeze_account(self, db, frozen_account):
        """Service should unfreeze account correctly."""
        service = AccountService()

        unfrozen_account = await service.unfreeze_account(db, frozen_account.id)

        assert unfrozen_account.status == "active"
        assert unfrozen_account.available_balance == unfrozen_account.current_balance

    @pytest.mark.integration
    async def test_unfreeze_active_account_fails(self, db, test_account):
        """Service should not allow unfreezing active account."""
        service = AccountService()

        with pytest.raises(ValueError, match="Cannot unfreeze account that is active"):
            await service.unfreeze_account(db, test_account.id)

    @pytest.mark.integration
    async def test_close_account_success(self, db, test_household):
        """Service should close account with zero balance."""
        service = AccountService()

        # Create account with zero balance
        zero_balance_account = Account(
            household_id=test_household.id,
            display_name="Zero Balance Account",
            account_type="CHECKING",
            current_balance=Decimal("0.00"),
            available_balance=Decimal("0.00"),
        )
        db.add(zero_balance_account)
        await db.commit()
        await db.refresh(zero_balance_account)

        closed_account = await service.close_account(db, zero_balance_account.id)

        assert closed_account.status == "closed"
        assert closed_account.available_balance == Decimal("0.00")

    @pytest.mark.integration
    async def test_close_account_with_balance_fails(self, db, test_account):
        """Service should not close account with non-zero balance."""
        service = AccountService()

        with pytest.raises(
            ValueError, match="Cannot close account with non-zero balance"
        ):
            await service.close_account(db, test_account.id)

    @pytest.mark.integration
    async def test_update_balance_debit(self, db, test_account):
        """Service should update balance with debit correctly."""
        service = AccountService()
        original_balance = test_account.current_balance
        debit_amount = Decimal("50.00")

        updated_account = await service.update_balance(
            db, test_account.id, debit_amount, is_debit=True
        )

        assert updated_account.current_balance == original_balance - debit_amount
        assert updated_account.available_balance == updated_account.current_balance

    @pytest.mark.integration
    async def test_update_balance_credit(self, db, test_account):
        """Service should update balance with credit correctly."""
        service = AccountService()
        original_balance = test_account.current_balance
        credit_amount = Decimal("100.00")

        updated_account = await service.update_balance(
            db, test_account.id, credit_amount, is_debit=False
        )

        assert updated_account.current_balance == original_balance + credit_amount
        assert updated_account.available_balance == updated_account.current_balance

    @pytest.mark.integration
    async def test_update_balance_frozen_account_fails(self, db, frozen_account):
        """Service should not update balance on frozen account."""
        service = AccountService()

        with pytest.raises(ValueError, match="Cannot update balance on frozen account"):
            await service.update_balance(
                db, frozen_account.id, Decimal("10.00"), is_debit=False
            )

    @pytest.mark.integration
    async def test_get_by_household(
        self, db, test_household, test_account, savings_account, closed_account
    ):
        """Service should get accounts by household."""
        service = AccountService()

        # Get all accounts (excluding closed by default)
        accounts = await service.get_by_household(db, test_household.id)

        account_ids = {acc.id for acc in accounts}
        assert test_account.id in account_ids
        assert savings_account.id in account_ids
        assert closed_account.id not in account_ids  # Closed excluded by default

        # Get all accounts including closed
        all_accounts = await service.get_by_household(
            db, test_household.id, include_closed=True
        )

        all_account_ids = {acc.id for acc in all_accounts}
        assert closed_account.id in all_account_ids

    @pytest.mark.integration
    async def test_get_by_type(self, db, test_household, test_account, savings_account):
        """Service should get accounts by type."""
        service = AccountService()

        # Get checking accounts
        checking_accounts = await service.get_by_type(db, test_household.id, "CHECKING")

        assert len(checking_accounts) >= 1
        assert all(acc.account_type == "CHECKING" for acc in checking_accounts)

        # Get savings accounts
        savings_accounts = await service.get_by_type(db, test_household.id, "SAVINGS")

        assert len(savings_accounts) >= 1
        assert all(acc.account_type == "SAVINGS" for acc in savings_accounts)

    @pytest.mark.integration
    async def test_get_nonexistent_account(self, db):
        """Service should return None for nonexistent account."""
        service = AccountService()

        account = await service.get(db, uuid4())
        assert account is None

    @pytest.mark.integration
    async def test_update_account(self, db, test_account):
        """Service should update account fields."""
        service = AccountService()

        update_data = AccountUpdate(
            display_name="Updated Account Name", description="Updated description"
        )

        updated_account = await service.update(db, test_account.id, update_data)

        assert updated_account.display_name == "Updated Account Name"


class TestAccountValidation:
    """Test account validation and error handling."""

    @pytest.mark.unit
    def test_account_create_validation(self, test_household):
        """AccountCreate schema should validate input."""
        # Valid creation
        valid_data = AccountCreate(
            household_id=test_household.id,
            display_name="Valid Account",
            account_type="CHECKING",
        )
        assert valid_data.display_name == "Valid Account"

        # Test display_name validation
        with pytest.raises(ValueError, match="Account display_name cannot be empty"):
            AccountCreate(
                household_id=test_household.id,
                display_name="   ",  # Just whitespace
                account_type="CHECKING",
            )

    @pytest.mark.unit
    def test_account_create_balance_validation(self, test_household):
        """AccountCreate should validate initial balance range."""
        # Valid balance
        valid_data = AccountCreate(
            household_id=test_household.id,
            display_name="Valid Account",
            account_type="CHECKING",
            initial_balance=Decimal("50000.00"),
        )
        assert valid_data.initial_balance == Decimal("50000.00")

        # Invalid balance - too high
        with pytest.raises(ValueError, match="Initial balance must be between"):
            AccountCreate(
                household_id=test_household.id,
                display_name="Invalid Account",
                account_type="CHECKING",
                initial_balance=Decimal("9999999.00"),
            )

    @pytest.mark.unit
    def test_account_update_validation(self):
        """AccountUpdate schema should validate updates."""
        # Valid update
        valid_update = AccountUpdate(display_name="Updated Name", status="frozen")
        assert valid_update.display_name == "Updated Name"
        assert valid_update.status == "frozen"

        # Invalid display_name
        with pytest.raises(ValueError, match="Account display_name cannot be empty"):
            AccountUpdate(display_name="   ")  # Just whitespace
