"""UserAccount relationship model (MVP).

Simplified ownership/permission link between a FinanceUser and an Account.
Uses RelationalPattern for relationship tracking. No state machine needed.
"""

from __future__ import annotations

from uuid import UUID  # noqa: TC003 - Required at runtime for SQLAlchemy Mapped[]

from sqlalchemy import Boolean
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import RelationalPattern


class UserAccount(RelationalPattern):
    """Link between user and account with basic permissions."""

    __tablename__ = "user_accounts"

    class Pattern:
        entity = "user_account"
        reference_prefix = "UA"
        track_changes = True
        change_retention = "1095d"

    can_view: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_write: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Convenience properties mapping to RelationalPattern fields
    @property
    def user_id(self) -> UUID:
        return self.entity_a_id

    @property
    def account_id(self) -> UUID:
        return self.entity_b_id

    def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
        user_id = kwargs.pop("user_id", None)
        account_id = kwargs.pop("account_id", None)

        if user_id is not None and account_id is not None:
            kwargs.setdefault("entity_a_type", "finance_user")
            kwargs.setdefault("entity_a_id", user_id)
            kwargs.setdefault("entity_b_type", "account")
            kwargs.setdefault("entity_b_id", account_id)
            kwargs.setdefault("relationship_type", "access")

        super().__init__(**kwargs)
