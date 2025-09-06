"""Utilities for generating database-backed reference numbers.

Provides PostgreSQL sequence-based generation for unique reference numbers
with configurable prefixes and year/month components.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from inspect import isawaitable
from typing import TYPE_CHECKING, Any

from sqlalchemy import text
from sqlalchemy.exc import DatabaseError

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

# Configure logging
logger = logging.getLogger(__name__)

# Validation pattern for sequence names (alphanumeric + underscore only)
SEQUENCE_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]+$")


def validate_sequence_name(seq_name: str) -> None:
    """Validate sequence name to prevent SQL injection.

    Args:
        seq_name: Name of sequence to validate

    Raises:
        ValueError: If sequence name contains invalid characters
    """
    if not SEQUENCE_NAME_PATTERN.match(seq_name):
        raise ValueError(
            f"Invalid sequence name '{seq_name}'. "
            "Only alphanumeric characters and underscores are allowed."
        )
    if len(seq_name) > 63:  # PostgreSQL identifier limit
        raise ValueError(
            f"Sequence name '{seq_name}' exceeds maximum length of 63 characters."
        )


async def ensure_pg_sequence(session: AsyncSession, seq_name: str) -> None:
    """Ensure a PostgreSQL sequence exists.

    Args:
        session: Active database session
        seq_name: Name of sequence to create

    Raises:
        ValueError: If sequence name is invalid
        DatabaseError: If sequence creation fails
    """
    from sqlalchemy.exc import IntegrityError

    validate_sequence_name(seq_name)

    # Use idempotent DDL. Handle race conditions where concurrent operations
    # might try to create the same sequence.
    try:
        logger.debug(f"Ensuring PostgreSQL sequence exists: {seq_name}")
        await session.execute(
            text(f"CREATE SEQUENCE IF NOT EXISTS {seq_name} START WITH 1")
        )
    except IntegrityError as e:
        # Race condition: another connection created it first. This is fine.
        logger.debug(f"Sequence {seq_name} already exists (race condition): {e}")
    except DatabaseError as e:
        logger.error(f"Failed to ensure sequence {seq_name}: {e}")
        raise


async def next_pg_value(session: AsyncSession, seq_name: str) -> int:
    """Get the next value from a PostgreSQL sequence.

    Args:
        session: Active database session
        seq_name: Name of sequence

    Returns:
        Next sequence value

    Raises:
        ValueError: If sequence name is invalid
        DatabaseError: If sequence doesn't exist or operation fails
    """
    validate_sequence_name(seq_name)

    # PostgreSQL requires the sequence name as a string literal in nextval()
    # We've already validated the sequence name, so it's safe to interpolate
    logger.debug(f"Getting next value from PostgreSQL sequence: {seq_name}")
    result = await session.execute(text(f"SELECT nextval('{seq_name}')"))
    raw = result.scalar_one()
    # Be tolerant of AsyncMock in tests which may make scalar_one() awaitable
    if isawaitable(raw):
        raw = await raw
    value = int(raw)
    logger.debug(f"PostgreSQL sequence {seq_name} returned: {value}")
    return value


def format_reference(
    prefix: str, year: int, n: int, max_len: int = 50, month: int | None = None
) -> str:
    """Format reference number ensuring it stays within column length.

    Args:
        prefix: Reference prefix (e.g., 'SKU', 'ACT')
        year: Year component
        n: Sequence number
        max_len: Maximum length of formatted reference
        month: Optional month component for monthly resets

    Returns:
        Formatted reference number (e.g., 'SKU-2025-000123' or 'SKU-2025-01-000123')

    Raises:
        ValueError: If reference cannot fit within max_len
    """
    if not prefix:
        prefix = "REF"

    # Validate inputs
    if n < 0:
        raise ValueError(f"Sequence number must be non-negative, got {n}")
    if year < 1900 or year > 9999:
        raise ValueError(f"Year must be between 1900 and 9999, got {year}")
    if month is not None and (month < 1 or month > 12):
        raise ValueError(f"Month must be between 1 and 12, got {month}")

    # Build base format
    base = f"{prefix}-{year}-{month:02d}-" if month is not None else f"{prefix}-{year}-"

    # Calculate available width for sequence number
    available_width = max_len - len(base)

    # Minimum width needed for the sequence number
    min_width = len(str(n))

    if min_width > available_width:
        # Cannot fit the number even without padding
        raise ValueError(
            f"Reference number too long: '{prefix}-{year}-{n}' "
            f"exceeds maximum length of {max_len} characters"
        )

    # Use padding up to 6 digits, but reduce if needed
    pad_width = min(6, available_width)
    pad_width = max(pad_width, min_width)  # Ensure we don't truncate

    formatted = f"{base}{n:0{pad_width}d}"

    # Final validation
    if len(formatted) > max_len:
        raise ValueError(
            f"Formatted reference '{formatted}' exceeds maximum length of {max_len}"
        )

    return formatted


async def next_reference_number(session: AsyncSession, model_cls: type[Any]) -> str:
    """Generate the next reference number for a model class.

    Uses PostgreSQL sequences to ensure globally unique reference numbers
    even under high concurrency.

    Args:
        session: Active database session
        model_cls: Model class to generate reference for

    Returns:
        Unique reference number in format '{PREFIX}-{YEAR}-{SEQUENCE}'

    Raises:
        ValueError: If reference generation fails or database is not PostgreSQL
        DatabaseError: If database operation fails
    """
    # Ensure we're using PostgreSQL
    if not session.bind or session.bind.dialect.name != "postgresql":
        raise ValueError(
            "Reference number generation requires PostgreSQL. "
            "SQLite and other databases are not supported."
        )

    # Extract configuration from model class
    pattern_config = getattr(model_cls, "Pattern", None)
    prefix = (
        getattr(pattern_config, "reference_prefix", "REF") if pattern_config else "REF"
    )
    reset_policy = (
        getattr(pattern_config, "reference_reset", "yearly")
        if pattern_config
        else "yearly"
    )

    # Get current time components
    now = datetime.now(UTC)
    year = now.year
    month = now.month if reset_policy == "monthly" else None

    # Get table name for sequence naming
    table_name = getattr(model_cls, "__tablename__", None)
    if not table_name:
        # Fallback to class name if no table name
        table_name = model_cls.__name__.lower()

    logger.debug(
        f"Generating reference number for {model_cls.__name__} "
        f"(table: {table_name}, prefix: {prefix}, year: {year})"
    )

    try:
        # Generate sequence value using PostgreSQL
        seq_name = f"{table_name}_ref_seq"
        await ensure_pg_sequence(session, seq_name)
        n = await next_pg_value(session, seq_name)

        # Format and return the reference number
        reference = format_reference(prefix, year, n, 50, month)
        logger.info(f"Generated reference number for {model_cls.__name__}: {reference}")
        return reference

    except (ValueError, DatabaseError) as e:
        logger.error(
            f"Failed to generate reference number for {model_cls.__name__}: {e}"
        )
        raise ValueError(
            f"Failed to generate reference number for {model_cls.__name__}: {e}"
        ) from e
