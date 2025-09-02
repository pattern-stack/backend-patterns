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
    """Mixin providing a unique reference number and helper methods."""

    @declared_attr
    def reference_number(cls) -> Mapped[str]:  # noqa: N805
        return mapped_column(
            String(50),
            unique=True,
            nullable=False,
            index=True,
            comment="Unique reference number",
        )

    async def ensure_reference_number(self, db: AsyncSession) -> None:
        """Ensure the model has a reference number before persistence."""
        if not getattr(self, "reference_number", None):
            self.reference_number = await next_reference_number(db, type(self))
