"""Router package for Finance Tracker API.

This package contains all the FastAPI routers for different features
of the finance tracker application.
"""

# Import all routers for easy access
from examples.finance_tracker.organisms.api.routers import (
    accounts,
    categories,
    finance_users,
    households,
    transactions,
    user_accounts,
    user_households,
)

__all__ = [
    "accounts",
    "categories",
    "finance_users",
    "households",
    "transactions",
    "user_accounts",
    "user_households",
]
