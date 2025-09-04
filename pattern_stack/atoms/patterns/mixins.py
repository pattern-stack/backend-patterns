"""Shared mixins for pattern models."""

from __future__ import annotations

import contextlib
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import String
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.core.reference_numbers import next_reference_number

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class ReferenceNumberMixin:
    """Mixin providing a unique reference number and helper methods.

    This mixin adds a reference_number field to any model and provides
    the ensure_reference_number() method to generate unique references
    using database sequences (PostgreSQL) or counter tables (SQLite).

    The reference number format is: {PREFIX}-{YEAR}-{SEQUENCE}
    where PREFIX comes from Pattern.reference_prefix (default 'REF').

    Example:
        class MyModel(ReferenceNumberMixin, BasePattern):
            class Pattern:
                reference_prefix = "ORD"

        # Reference numbers will be: ORD-2025-000001, ORD-2025-000002, etc.
    """

    @declared_attr
    def reference_number(cls) -> Mapped[str | None]:  # noqa: N805
        """Unique reference number field.

        Made nullable to support test fixtures and direct instantiation.
        The service layer ensures this is populated before persistence.
        """
        return mapped_column(
            String(50),
            unique=True,
            nullable=True,  # Allow NULL for tests and fixtures
            index=True,
            comment="Unique reference number",
        )

    async def ensure_reference_number(self, db: AsyncSession) -> None:
        """Ensure the model has a reference number before persistence.

        This method is called automatically by BaseService.create() and
        bulk_create() to generate unique reference numbers using database
        sequences.

        Args:
            db: Active database session

        Raises:
            ValueError: If reference generation fails
        """
        # If it's missing or was only a placeholder, replace using DB-backed sequence
        current = getattr(self, "reference_number", None)
        is_placeholder = getattr(self, "_is_placeholder_reference", False)
        placeholder_value = getattr(self, "_placeholder_reference_value", None)

        # If user replaced the placeholder explicitly, preserve it
        if (
            is_placeholder
            and current
            and placeholder_value
            and current != placeholder_value
        ):
            with contextlib.suppress(Exception):
                delattr(self, "_is_placeholder_reference")
                delattr(self, "_placeholder_reference_value")
            return

        if not current or is_placeholder:
            self.reference_number = await next_reference_number(db, type(self))
            # Clear flags
            for attr in ("_is_placeholder_reference", "_placeholder_reference_value"):
                if hasattr(self, attr):
                    with contextlib.suppress(Exception):
                        delattr(self, attr)

    def _generate_reference_number(self, session: Any = None) -> str | Any:
        """Generate a reference number.

        This method handles both sync and async cases for compatibility:
        - When called without session: Returns a local placeholder string
        - When called with session: Returns a coroutine for DB sequence generation

        Args:
            session: Optional database session for sequence generation

        Returns:
            String (no session) or Coroutine (with session)
        """
        # If session is provided, return an async function for DB sequences
        if session is not None:

            async def _async_generate() -> str:
                from pattern_stack.core.reference_numbers import next_reference_number

                return await next_reference_number(session, type(self))

            return _async_generate()

        # Otherwise generate a local placeholder synchronously
        # BasePattern provides _get_pattern_config
        prefix = (
            getattr(self, "_get_pattern_config", lambda k, d=None: d)(
                "reference_prefix", "REF"
            )
            or "REF"
        )
        reset_policy = getattr(self, "_get_pattern_config", lambda k, d=None: d)(
            "reference_reset", "yearly"
        )
        now = datetime.now(UTC)
        year = now.year
        month = now.month
        # Derive a rolling 6-digit number from current time for low collision risk
        n = int(now.timestamp() * 1000) % 1_000_000
        # Build format with optional monthly component
        if str(reset_policy).lower() == "monthly":
            base = f"{prefix}-{year:04d}-{month:02d}-"
        else:
            base = f"{prefix}-{year:04d}-"
        pad = 6
        candidate = f"{base}{n:0{pad}d}"
        # Trim padding if necessary to respect 50-char limit
        if len(candidate) > 50:
            excess = len(candidate) - 50
            pad = max(1, pad - excess)
            candidate = f"{base}{n:0{pad}d}"
        return candidate
