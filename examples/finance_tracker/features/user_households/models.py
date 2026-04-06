"""UserHousehold relationship model.

Represents membership of a FinanceUser in a Household with lifecycle states.
Combines RelationalPattern (relationship metadata + lifecycle bounds)
with EventPattern (state machine for invitation → active → suspended → removed).

Uses entity aliases to provide domain-friendly property access
(user_id, household_id) without manual property boilerplate.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import ClassVar
from uuid import UUID  # noqa: TC003 - Required at runtime for SQLAlchemy Mapped[]

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import EventPattern, RelationalPattern


class UserHousehold(RelationalPattern, EventPattern):
    """Membership of a user in a household with role and state."""

    __tablename__ = "user_households"

    class Pattern:
        entity = "user_household"
        reference_prefix = "UH"

        # Entity aliases — generates user_id, user_type, household_id, household_type
        entity_a_alias = "user"
        entity_b_alias = "household"
        entity_a_default_type = "finance_user"
        entity_b_default_type = "household"
        default_relationship_type = "member"

        # Invitation and lifecycle management
        states: ClassVar = {
            "invited": ["active", "suspended", "removed"],
            "active": ["suspended", "removed"],
            "suspended": ["active", "removed"],
            "removed": [],
        }
        initial_state = "invited"

        emit_state_transitions = True
        track_changes = True
        change_retention = "1095d"

    # Role within the household
    role: Mapped[str] = mapped_column(
        String(20),
        default="MEMBER",
        nullable=False,
        comment="Role in household: OWNER, ADMIN, MEMBER, VIEWER",
    )

    invited_by: Mapped[UUID | None] = mapped_column(nullable=True, comment="Inviter")
    invited_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
        comment="Invitation timestamp",
    )
