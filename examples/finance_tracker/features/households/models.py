"""Household model for finance tracker.

Implements the Household entity using ActorPattern to represent organizational
units that group users and own financial data.
"""

from typing import Any

from pattern_stack.atoms.patterns import ActorPattern


class Household(ActorPattern):
    """Household entity representing a family or organization unit.

    Uses ActorPattern configured as an "organization" type actor.
    All household-specific data goes in the profile_data JSON field.
    """

    __tablename__ = "households"

    class Pattern:
        """Pattern configuration for Household."""

        entity = "household"
        reference_prefix = "HH"  # Generates: HH-2024-ABC123

        # TODO: BE-59 - When field defaults are supported, replace __init__ with:
        # field_defaults = {
        #     "actor_type": "organization"
        # }

        # Change tracking
        track_changes = True
        change_retention = "1095d"  # 3 years for household data

    def __init__(self, **kwargs: Any) -> None:
        """Initialize household with organization actor type.

        TODO: BE-59 - Remove this __init__ once field defaults are supported in Pattern.

        Args:
            **kwargs: Field values for the household
        """
        # Force actor_type to "organization" for all households
        kwargs["actor_type"] = "organization"

        super().__init__(**kwargs)
