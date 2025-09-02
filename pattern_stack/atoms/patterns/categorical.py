"""CategoricalPattern for simple classification and tagging entities.

CategoricalPattern provides base functionality for flat categorization such as
tags, labels, and statuses. For hierarchical categorization, use HierarchicalPattern
or compose both patterns.
"""

import re
import unicodedata
from datetime import UTC, datetime
from typing import Any, ClassVar

from sqlalchemy import Boolean, Integer, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.base import BasePattern


class CategoricalPattern(BasePattern):
    """Pattern for simple classification and tagging entities.

    CategoricalPattern extends BasePattern to provide functionality for:
    - Flat categorization (tags, labels, statuses)
    - Automatic slug generation for URL-safe identifiers
    - Display customization with colors and icons
    - Ordering and activation management

    For hierarchical categorization, use HierarchicalPattern or compose both patterns.

    Migration from hierarchical usage:
        If you were using parent_id for hierarchical relationships, migrate to
        HierarchicalPattern or compose both patterns when hierarchy is needed:
        ```python
        class ProductCategory(CategoricalPattern, HierarchicalPattern):
            pass
        ```

    Example:
        >>> category = CategoricalPattern(
        ...     name="Technology",
        ...     color="#0066CC",
        ...     icon="fa-laptop"
        ... )
        >>> # Slug is auto-generated: "technology"
        >>> # Reference number: "CAT-2024-ABC123"

        >>> # Tags are flat - no parent-child relationships
        >>> tag1 = CategoricalPattern(name="Python")
        >>> tag2 = CategoricalPattern(name="FastAPI")
    """

    __abstract__ = (
        True  # CategoricalPattern is meant to be inherited, not used directly
    )

    # Field length constants
    MAX_NAME_LENGTH = 255
    MAX_SLUG_LENGTH = 255
    MAX_DESCRIPTION_LENGTH = 1000
    MAX_COLOR_LENGTH = 7
    MAX_ICON_LENGTH = 50
    MAX_REFERENCE_LENGTH = 50

    # Pattern configuration
    class Pattern:
        """Configuration for CategoricalPattern."""

        entity = "category"
        reference_prefix = "CAT"  # Can be overridden in subclasses
        track_changes = True
        change_retention = "365d"
        track_changes_exclude: ClassVar[list[str]] = ["updated_at", "sort_order"]

    # Reference number for tracking
    reference_number: Mapped[str] = mapped_column(
        String(MAX_REFERENCE_LENGTH),
        unique=True,
        nullable=False,
        index=True,
        comment="Unique reference number",
    )

    # Core classification fields
    name: Mapped[str] = mapped_column(
        String(MAX_NAME_LENGTH), nullable=False, index=True, comment="Category name"
    )

    slug: Mapped[str] = mapped_column(
        String(MAX_SLUG_LENGTH),
        unique=True,
        nullable=False,
        index=True,
        comment="URL-safe identifier",
    )

    description: Mapped[str | None] = mapped_column(
        String(MAX_DESCRIPTION_LENGTH), nullable=True, comment="Category description"
    )

    # Display fields
    color: Mapped[str | None] = mapped_column(
        String(MAX_COLOR_LENGTH), nullable=True, comment="Hex color code for UI display"
    )

    icon: Mapped[str | None] = mapped_column(
        String(MAX_ICON_LENGTH), nullable=True, comment="Icon identifier for UI display"
    )

    # Management fields
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
        comment="Whether category is active",
    )

    sort_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        index=True,
        comment="Display order for listing",
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize CategoricalPattern with validation and slug generation.

        Args:
            **kwargs: Field values for the category

        Raises:
            ValueError: If required fields are missing or invalid
        """
        # Validate required fields
        if "name" not in kwargs:
            raise ValueError("name is required")

        # Validate field lengths
        if len(kwargs.get("name", "")) > self.MAX_NAME_LENGTH:
            raise ValueError(f"name exceeds maximum length of {self.MAX_NAME_LENGTH}")

        if kwargs.get("icon") and len(kwargs["icon"]) > self.MAX_ICON_LENGTH:
            raise ValueError(f"icon exceeds maximum length of {self.MAX_ICON_LENGTH}")

        # Auto-generate slug if not provided
        if "slug" not in kwargs or not kwargs["slug"]:
            kwargs["slug"] = self._generate_slug(kwargs["name"])

        # Validate and sanitize color format if provided
        if "color" in kwargs and kwargs["color"] is not None:
            color = kwargs["color"]
            # Ensure color starts with #
            if not color.startswith("#"):
                raise ValueError(f"Invalid hex color: {color}")
            # Strip any non-hex characters after # for security
            sanitized_color = "#" + re.sub(r"[^0-9a-fA-F]", "", color[1:])
            if not self._is_valid_hex_color(sanitized_color):
                raise ValueError(f"Invalid hex color: {color}")
            kwargs["color"] = sanitized_color

        # Reference number will be generated via ensure_reference_number(db)

        # Set defaults
        if "is_active" not in kwargs:
            kwargs["is_active"] = True

        if "sort_order" not in kwargs:
            kwargs["sort_order"] = 0

        super().__init__(**kwargs)

    async def _generate_reference_number(self, session: Any) -> str:
        """Generate a reference number using DB-backed sequence (BE-65)."""
        pattern_config = getattr(self.__class__, "Pattern", None)
        prefix = (
            getattr(pattern_config, "reference_prefix", "CAT")
            if pattern_config
            else "CAT"
        )
        reset = (
            getattr(pattern_config, "sequence_period", "yearly")
            if pattern_config
            else "yearly"
        )
        now = datetime.now(UTC)
        if reset == "yearly":
            period = f"{now.year}"
        elif reset == "monthly":
            period = f"{now.year}-{now.month:02d}"
        elif reset == "daily":
            period = f"{now.year}-{now.month:02d}-{now.day:02d}"
        elif reset in ("never", "none"):
            period = ""
        else:
            period = f"{now.year}"

        from pattern_stack.atoms.patterns.sequences import (
            format_sequence_number,
            get_next_sequence,
        )

        seq = await get_next_sequence(session, prefix, period)
        return format_sequence_number(prefix, period, seq)

    def _generate_slug(self, text: str) -> str:
        """Generate URL-safe slug from text.

        Args:
            text: Text to convert to slug

        Returns:
            URL-safe slug
        """
        # Normalize unicode characters (é -> e, etc)
        text = unicodedata.normalize("NFKD", text)
        text = text.encode("ascii", "ignore").decode("ascii")

        # Convert to lowercase
        slug = text.lower()

        # Replace non-alphanumeric characters with hyphens
        slug = re.sub(r"[^a-z0-9]+", "-", slug)

        # Remove leading/trailing hyphens
        slug = slug.strip("-")

        # Collapse multiple hyphens
        return re.sub(r"-+", "-", slug)

    def _is_valid_hex_color(self, color: str) -> bool:
        """Validate hex color format.

        Args:
            color: Color string to validate

        Returns:
            True if valid hex color, False otherwise
        """
        # Match #RGB or #RRGGBB format
        pattern = r"^#(?:[0-9a-fA-F]{3}){1,2}$"
        return bool(re.match(pattern, color))

    def validate(self) -> None:
        """Validate the categorical pattern instance.

        This method provides a hook for subclasses to add custom validation logic.
        Basic field validation is already performed in __init__, but this method
        can be overridden to add domain-specific validation rules.

        Raises:
            ValueError: If validation fails
        """
        # Hook for subclasses to add custom validation
        # Basic validation is handled in __init__

    async def validate_unique_slug(self, db: AsyncSession) -> None:
        """Validate that slug is unique across all categories.

        Args:
            db: Database session

        Raises:
            ValueError: If slug is not unique
        """
        # Build query to check for duplicate slug
        query = select(self.__class__).where(self.__class__.slug == self.slug)

        # Only exclude self if we have an id (not a new instance)
        if self.id:
            query = query.where(self.__class__.id != self.id)

        result = await db.execute(query)
        existing = result.scalar_one_or_none()

        if existing:
            raise ValueError(f"Slug '{self.slug}' already exists")
