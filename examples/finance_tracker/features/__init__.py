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
"""

# Import only the new relationship features we've implemented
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
    # Relationship features - newly implemented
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
