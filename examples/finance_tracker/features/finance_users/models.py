"""FinanceUser model for finance tracker.

Implements the FinanceUser entity using ActorPattern to represent individual
users who belong to households and manage financial data.
"""

from typing import Any, ClassVar

from pattern_stack.atoms.patterns import ActorPattern
from pattern_stack.atoms.patterns.fields import Field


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

        # BE-59 implemented - use field defaults instead of __init__ override
        field_defaults: ClassVar[dict[str, Any]] = {"actor_type": "user"}

        # Change tracking
        track_changes = True
        change_retention = "730d"  # 2 years for user data

    # Additional user-specific fields
    first_name: str = Field(
        str, max_length=100, required=True, description="User's first name"
    )
    last_name: str = Field(
        str, max_length=100, required=True, description="User's last name"
    )
    is_active: bool = Field(
        bool, default=True, required=True, description="Whether user account is active"
    )
    preferences: dict[str, Any] = Field(
        dict,
        default=dict,
        required=True,
        description="User preferences and settings (theme, currency, timezone, etc.)",
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize finance user with user actor type.

        Args:
            **kwargs: Field values for the finance user
        """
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
