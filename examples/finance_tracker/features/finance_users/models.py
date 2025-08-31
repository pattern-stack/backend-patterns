"""FinanceUser model for finance tracker.

Implements the FinanceUser entity using ActorPattern to represent individual
users who belong to households and manage financial data.
"""

from typing import Any

from sqlalchemy import JSON, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import ActorPattern


class FinanceUser(ActorPattern):
    """FinanceUser entity representing individual users in the finance tracker.

    Uses ActorPattern configured as a "user" type actor.
    Named FinanceUser to avoid conflicts with existing User feature.
    """

    __tablename__ = "finance_users"

    class Pattern:
        """Pattern configuration for FinanceUser."""

        entity = "finance_user"
        reference_prefix = "USR"  # Generates: USR-2024-DEF456

        # TODO: BE-59 - When field defaults are supported, replace __init__ with:
        # field_defaults = {
        #     "actor_type": "user"
        # }

        # Change tracking
        track_changes = True
        change_retention = "730d"  # 2 years for user data

    # Additional user-specific fields
    first_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="User's first name"
    )
    last_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="User's last name"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, comment="Whether user account is active"
    )
    preferences: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        comment="User preferences and settings (theme, currency, timezone, etc.)",
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize finance user with user actor type.

        TODO: BE-59 - Remove this __init__ once field defaults are supported in Pattern.

        Args:
            **kwargs: Field values for the finance user
        """
        # Force actor_type to "user" for all finance users
        kwargs["actor_type"] = "user"

        # Combine first and last name for display_name if not provided
        if (
            "display_name" not in kwargs
            and "first_name" in kwargs
            and "last_name" in kwargs
        ):
            kwargs["display_name"] = f"{kwargs['first_name']} {kwargs['last_name']}"

        super().__init__(**kwargs)

    @property
    def full_name(self) -> str:
        """Get user's full name.

        Returns:
            Full name combining first_name and last_name
        """
        return f"{self.first_name} {self.last_name}"
