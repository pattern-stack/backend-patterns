"""UserHousehold relationship model.

Represents membership of a FinanceUser in a Household with lifecycle states.
Combines RelationalPattern (relationship metadata + lifecycle bounds)
with EventPattern (state machine for invitation → active → suspended → removed).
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

    # Convenience bridge properties mapping to RelationalPattern fields
    @property
    def user_id(self) -> UUID:
        return self.entity_a_id

    @property
    def household_id(self) -> UUID:
        return self.entity_b_id

    def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
        # Allow friendly kwargs and map to RelationalPattern requirements
        user_id = kwargs.pop("user_id", None)
        household_id = kwargs.pop("household_id", None)

        if user_id is not None and household_id is not None:
            kwargs.setdefault("entity_a_type", "finance_user")
            kwargs.setdefault("entity_a_id", user_id)
            kwargs.setdefault("entity_b_type", "household")
            kwargs.setdefault("entity_b_id", household_id)
            kwargs.setdefault("relationship_type", "member")

        super().__init__(**kwargs)
