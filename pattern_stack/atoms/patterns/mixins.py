"""Shared mixins for pattern models."""

from __future__ import annotations

from typing import TYPE_CHECKING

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
        if not getattr(self, "reference_number", None):
            self.reference_number = await next_reference_number(db, type(self))
