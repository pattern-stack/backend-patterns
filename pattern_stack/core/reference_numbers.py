"""Utilities for generating database-backed reference numbers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import text

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


async def ensure_pg_sequence(session: AsyncSession, seq_name: str) -> None:
    """Ensure a PostgreSQL sequence exists.

    Args:
        session: Active database session
        seq_name: Name of sequence to create
    """
    await session.execute(text(f"CREATE SEQUENCE IF NOT EXISTS {seq_name}"))


async def next_pg_value(session: AsyncSession, seq_name: str) -> int:
    """Get the next value from a PostgreSQL sequence."""
    result = await session.execute(text(f"SELECT nextval('{seq_name}')"))
    return int(result.scalar_one())


async def next_sqlite_value(session: AsyncSession, key: str) -> int:
    """Get the next sequence value for SQLite using an UPSERT counter."""
    await session.execute(
        text(
            "CREATE TABLE IF NOT EXISTS reference_counters ("
            "key TEXT PRIMARY KEY, value INTEGER NOT NULL)"
        )
    )
    stmt = text(
        "INSERT INTO reference_counters(key, value) VALUES (:key, 1) "
        "ON CONFLICT(key) DO UPDATE SET value = reference_counters.value + 1 "
        "RETURNING value"
    )
    result = await session.execute(stmt, {"key": key})
    return int(result.scalar_one())


def format_reference(prefix: str, year: int, n: int, max_len: int = 50) -> str:
    """Format reference number ensuring it stays within column length."""
    base = f"{prefix}-{year}-"
    width = max_len - len(base)
    width = max(width, 0)
    seq = f"{n:0{width}d}"
    return f"{base}{seq}"


async def next_reference_number(session: AsyncSession, model_cls: type[Any]) -> str:
    """Generate the next reference number for a model class."""
    prefix = getattr(getattr(model_cls, "Pattern", None), "reference_prefix", "REF")
    year = datetime.now(UTC).year
    table_name = getattr(model_cls, "__tablename__", model_cls.__name__.lower())

    if session.bind.dialect.name == "postgresql":
        seq_name = f"{table_name}_ref_seq"
        await ensure_pg_sequence(session, seq_name)
        n = await next_pg_value(session, seq_name)
    else:
        n = await next_sqlite_value(session, table_name)

    return format_reference(prefix, year, n, 50)
