"""Database-backed sequence generation for reference numbers.

This module provides atomic sequence generation with period-based reset logic
for generating sequential reference numbers like 'INV-2024-01-0001'.
"""

from datetime import datetime
from typing import TYPE_CHECKING, cast

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class Sequence(Base):
    """Database table for managing sequential counters.

    Each sequence is identified by a prefix and period combination,
    allowing for period-based resets (daily, monthly, yearly, or never).
    """

    __tablename__ = "sequences"
    __table_args__ = (
        UniqueConstraint("prefix", "period", name="uq_sequences_prefix_period"),
    )

    prefix: Mapped[str] = mapped_column(String(20), primary_key=True)
    period: Mapped[str] = mapped_column(String(20), primary_key=True, default="")
    current_value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        server_default=func.now(),
        onupdate=func.now(),
    )


async def get_next_sequence(
    session: "AsyncSession", prefix: str, period: str = ""
) -> int:
    """Get the next sequence number for a given prefix and period.

    This function atomically increments and returns the next sequence number.
    If the sequence doesn't exist, it creates it starting from 1.

    Args:
        session: Database session
        prefix: Sequence prefix (e.g., "INV", "BKG")
        period: Period identifier (e.g., "2024-01" for monthly reset)

    Returns:
        The next sequence number (starting from 1)

    Example:
        >>> seq = await get_next_sequence(session, "INV", "2024-01")
        >>> print(seq)  # 1 (first time), 2 (second time), etc.
    """
    # PostgreSQL-specific UPSERT with atomic increment
    if (
        hasattr(session.bind.dialect, "name")
        and session.bind.dialect.name == "postgresql"
    ):
        stmt = (
            pg_insert(Sequence)
            .values(prefix=prefix, period=period, current_value=1)
            .on_conflict_do_update(
                index_elements=["prefix", "period"],
                set_={"current_value": Sequence.current_value + 1},
            )
            .returning(Sequence.current_value)
        )
        result = await session.execute(stmt)
        await session.flush()  # Ensure the change is visible
        return result.scalar_one()

    # Fallback for other databases (less efficient but works)
    # First, try to get existing sequence
    select_stmt = (
        select(Sequence)
        .where(
            Sequence.prefix == prefix,
            Sequence.period == period,
        )
        .with_for_update()
    )  # Lock the row

    result = await session.execute(select_stmt)
    seq_obj = cast("Sequence | None", result.scalar_one_or_none())

    if seq_obj is not None:
        # Increment existing sequence
        seq_obj.current_value += 1
        seq_obj.updated_at = func.now()
        next_value: int = seq_obj.current_value
    else:
        # Create new sequence starting at 1
        new_seq = Sequence(prefix=prefix, period=period, current_value=1)
        session.add(new_seq)
        next_value = 1

    await session.flush()  # Ensure the change is visible
    return int(next_value)


def format_sequence_number(
    prefix: str, period: str, sequence: int, min_digits: int = 4
) -> str:
    """Format a sequence number into a reference number.

    Args:
        prefix: Reference prefix (e.g., "INV")
        period: Period string (e.g., "2024-01")
        sequence: Sequence number
        min_digits: Minimum digits for sequence (default: 4)

    Returns:
        Formatted reference number (e.g., "INV-2024-01-0001")

    Example:
        >>> format_sequence_number("INV", "2024-01", 1)
        "INV-2024-01-0001"
        >>> format_sequence_number("BKG", "", 42, min_digits=6)
        "BKG-000042"
    """
    seq_str = str(sequence).zfill(min_digits)

    if period:
        return f"{prefix}-{period}-{seq_str}"
    return f"{prefix}-{seq_str}"
