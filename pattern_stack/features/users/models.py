"""User model for Pattern Stack blessed users feature.

Implements the User entity using ActorPattern to represent individual
users who can authenticate and own resources within applications.
"""

from typing import Any, ClassVar

from pattern_stack.atoms.patterns import ActorPattern
from pattern_stack.atoms.patterns.fields import Field


class User(ActorPattern):
    """User entity representing authenticated users in Pattern Stack applications.

    Uses ActorPattern configured as a "user" type actor, providing:
    - Reference number generation (USR-2025-ABC123)
    - Display name management
    - Activity tracking
    - Contact information (email, phone)

    This model handles user identity and profile data only.
    Authentication logic (login, tokens) belongs in the auth feature.
    """

    __tablename__ = "users"

    class Pattern:
        """Pattern configuration for User."""

        entity = "user"
        reference_prefix = "USR"  # Generates: USR-2025-ABC123

        # Python-side field defaults (applied during __init__)
        # Note: Field(default=X) sets DB-level defaults, these set Python-side defaults
        field_defaults: ClassVar[dict[str, Any]] = {
            "actor_type": "user",
            "is_active": True,
            "oauth_accounts": dict,  # callable - will create new {} each time
        }

        # Change tracking
        track_changes = True
        change_retention = "730d"  # 2 years for user data

    # Identity fields
    first_name = Field(
        str,
        max_length=100,
        required=True,
        description="User's first name",
        ui_label="First Name",
        ui_type="text",
        ui_importance="primary",
        ui_group="identity",
        ui_placeholder="Enter first name...",
        ui_visible=True,
        ui_sortable=True,
        ui_filterable=True,
    )
    last_name = Field(
        str,
        max_length=100,
        required=True,
        description="User's last name",
        ui_label="Last Name",
        ui_type="text",
        ui_importance="primary",
        ui_group="identity",
        ui_placeholder="Enter last name...",
        ui_visible=True,
        ui_sortable=True,
        ui_filterable=True,
    )

    # Security fields - nullable for OAuth-only users
    password_hash = Field(
        str,
        max_length=255,
        nullable=True,
        description="Hashed password (nullable for OAuth-only users)",
        ui_label="Password",
        ui_type="password",
        ui_importance="secondary",
        ui_group="security",
        ui_visible=False,
        ui_sortable=False,
        ui_filterable=False,
    )

    # Status field - for soft deactivation
    is_active = Field(
        bool,
        default=True,
        required=True,
        index=True,
        description="Whether user is active",
        ui_label="Active",
        ui_type="boolean",
        ui_importance="secondary",
        ui_group="status",
        ui_visible=True,
        ui_sortable=True,
        ui_filterable=True,
    )

    # OAuth linking support (future)
    oauth_accounts = Field(
        dict,
        default=dict,
        required=True,
        description="OAuth account links (provider -> account_id mapping)",
        ui_label="OAuth Accounts",
        ui_type="json",
        ui_importance="tertiary",
        ui_group="security",
        ui_visible=False,
        ui_sortable=False,
        ui_filterable=False,
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize user with auto-generated display_name.

        Args:
            **kwargs: Field values for the user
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
