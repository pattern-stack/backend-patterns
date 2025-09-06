"""Household model for finance tracker.

Implements the Household entity using ActorPattern to represent organizational
units that group users and own financial data.
"""

from typing import Any, ClassVar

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

        # BE-59 implemented - use field defaults instead of __init__ override
        field_defaults: ClassVar[dict[str, Any]] = {"actor_type": "organization"}

        # Change tracking
        track_changes = True
        change_retention = "1095d"  # 3 years for household data
