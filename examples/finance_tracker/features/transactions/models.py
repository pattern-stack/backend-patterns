"""Transaction model for finance tracker.

Implements the Transaction entity using EventPattern with a minimal
state machine (pending → active) suitable for MVP import/enrichment.
"""

from __future__ import annotations

from decimal import Decimal  # noqa: TC003 - Required at runtime for SQLAlchemy Mapped[]
from typing import ClassVar
from uuid import UUID  # noqa: TC003 - Required at runtime for SQLAlchemy Mapped[]

from sqlalchemy import JSON, Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import EventPattern


class Transaction(EventPattern):
    """Financial transaction imported from a source and enriched.

    Lifecycle:
    - pending: just imported, needs categorization/assignment
    - active: enriched and ready for reporting
    """

    __tablename__ = "transactions"

    class Pattern:
        entity = "transaction"
        reference_prefix = "TXN"

        # Minimal state machine for MVP
        states: ClassVar = {
            "pending": ["active"],
            "active": [],
        }
        initial_state = "pending"

        # Emit state transitions and retain change history 7 years
        emit_state_transitions = True
        track_changes = True
        change_retention = "2555d"

    # Required fields
    account_id: Mapped[UUID] = mapped_column(
        ForeignKey("accounts.id"),
        nullable=False,
        index=True,
        comment="Account this transaction belongs to",
    )

    # Optional categorization (must be child category; validated elsewhere)
    subcategory_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id"),
        nullable=True,
        index=True,
        comment="Assigned subcategory (child category only)",
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment="Transaction amount (positive for credits, negative for debits)",
    )

    description: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Description from the source (bank, importer)",
    )

    transaction_date: Mapped[object] = mapped_column(  # Date only for reporting
        Date,
        nullable=False,
        index=True,
        comment="Posting/transaction date",
    )

    assigned_users: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="List of assigned user IDs (UUID strings)",
    )

    # Convenience properties for state checks
    @property
    def is_pending(self) -> bool:  # For response schema convenience
        return str(self.state) == "pending"

    @property
    def is_active(self) -> bool:
        return str(self.state) == "active"

    @property
    def needs_categorization(self) -> bool:
        return self.is_pending and self.subcategory_id is None
