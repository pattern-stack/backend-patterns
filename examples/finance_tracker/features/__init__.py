"""Finance Tracker features package.

This package contains all feature modules for the Finance Tracker demo application.
Each feature follows Atomic Architecture patterns and demonstrates specific
functionality within the finance tracking domain.

Features:
- accounts: Bank and financial account management
- categories: Transaction categorization hierarchy
- finance_users: User management for finance context
- households: Multi-user financial groupings
- transactions: Financial transaction processing with state management
- user_accounts: User-account relationship management (RelationalPattern)
- user_households: User-household membership with lifecycle (RelationalPattern + EventPattern)

NOTE: All models are imported here to ensure SQLAlchemy foreign key resolution.
This is a centralized registry that prevents NoReferencedTableError when using
models in scripts or services. Just import from this module instead of individual
feature modules.
"""

# Import all models to register with SQLAlchemy metadata (prevents FK resolution errors)
from examples.finance_tracker.features.accounts.models import Account
from examples.finance_tracker.features.categories.models import Category
from examples.finance_tracker.features.finance_users.models import FinanceUser
from examples.finance_tracker.features.households.models import Household
from examples.finance_tracker.features.transactions.models import Transaction

# Import relationship features with full exports
from examples.finance_tracker.features.user_accounts import (
    UserAccount,
    UserAccountCreate,
    UserAccountResponse,
    UserAccountService,
    UserAccountUpdate,
)
from examples.finance_tracker.features.user_households import (
    UserHousehold,
    UserHouseholdCreate,
    UserHouseholdResponse,
    UserHouseholdService,
    UserHouseholdUpdate,
)

__all__ = [
    # Core entity models
    "Account",
    "Category",
    "FinanceUser",
    "Household",
    "Transaction",
    # Relationship features - models, schemas, services
    "UserAccount",
    "UserAccountCreate",
    "UserAccountResponse",
    "UserAccountService",
    "UserAccountUpdate",
    "UserHousehold",
    "UserHouseholdCreate",
    "UserHouseholdResponse",
    "UserHouseholdService",
    "UserHouseholdUpdate",
]
