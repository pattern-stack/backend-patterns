"""Account feature for finance tracker.

This module provides account management functionality using ActorPattern
for consistency with the existing finance tracker architecture.
"""

from examples.finance_tracker.features.accounts.models import Account
from examples.finance_tracker.features.accounts.service import AccountService

__all__ = ["Account", "AccountService"]
