"""CategoricalPattern for classification and tagging entities.

CategoricalPattern provides base functionality for any entity that classifies
or categorizes other entities, including tags, labels, statuses, and hierarchical
categories.
"""

import re
import unicodedata
import uuid
from datetime import UTC, datetime
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, Integer, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.base import BasePattern


class CategoricalPattern(BasePattern):
    """Pattern for classification and tagging entities.

    CategoricalPattern extends BasePattern to provide functionality for:
    - Hierarchical categorization with parent-child relationships
    - Automatic slug generation for URL-safe identifiers
    - Display customization with colors and icons
    - Ordering and activation management

    Example:
        >>> category = CategoricalPattern(
        ...     name="Technology",
        ...     color="#0066CC",
        ...     icon="fa-laptop"
        ... )
        >>> # Slug is auto-generated: "technology"
        >>> # Reference number: "CAT-2024-ABC123"
        
        >>> # Create hierarchy
        >>> parent = CategoricalPattern(name="Science")
        >>> child = CategoricalPattern(
        ...     name="Physics",
        ...     parent_id=parent.id
        ... )
        >>> ancestors = await child.get_ancestors(db)  # Returns [parent]
    """

    __tablename__ = "categories"
    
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
        reference_prefix = "CAT"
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
        comment="Display order among siblings",
    )

    # Hierarchy support
    parent_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="Parent category for hierarchy",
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
                raise ValueError("Color must start with #")
            # Strip any non-hex characters after # for security
            sanitized_color = "#" + re.sub(r"[^0-9a-fA-F]", "", color[1:])
            if not self._is_valid_hex_color(sanitized_color):
                raise ValueError(f"Invalid hex color: {color}")
            kwargs["color"] = sanitized_color

        # Generate reference number if not provided
        if "reference_number" not in kwargs:
            kwargs["reference_number"] = self._generate_reference_number()

        # Set defaults
        if "is_active" not in kwargs:
            kwargs["is_active"] = True

        if "sort_order" not in kwargs:
            kwargs["sort_order"] = 0

        super().__init__(**kwargs)

    def _generate_reference_number(self) -> str:
        """Generate a reference number with CAT prefix.

        Returns:
            Reference number like CAT-2024-ABC123
        """
        now = datetime.now(UTC)
        unique_id = uuid.uuid4().hex[:6].upper()
        return f"CAT-{now.year}-{unique_id}"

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

        Performs validation including:
        - Circular reference prevention in hierarchy
        - Field constraint validation

        Raises:
            ValueError: If validation fails
        """
        # Basic self-reference check
        if self.parent_id and self.id and self.parent_id == self.id:
            raise ValueError(
                "Circular reference detected: category cannot be its own parent"
            )

    async def validate_hierarchy(self, db: AsyncSession) -> None:
        """Validate hierarchy to prevent circular references.

        Args:
            db: Database session

        Raises:
            ValueError: If circular reference is detected
        """
        if not self.parent_id:
            return

        # Check if setting this parent would create a circular reference
        # by checking if this category is an ancestor of the proposed parent
        current_id: UUID | None = self.parent_id
        visited = set()

        while current_id:
            if current_id == self.id:
                raise ValueError("Circular reference detected in hierarchy")

            if current_id in visited:
                # Already visited, cycle detected
                raise ValueError("Circular reference detected in hierarchy")

            visited.add(current_id)

            # Get the parent of current
            query = select(CategoricalPattern).where(
                CategoricalPattern.id == current_id
            )
            result = await db.execute(query)
            parent = result.scalar_one_or_none()

            current_id = parent.parent_id if parent else None

    async def validate_unique_slug_in_parent(self, db: AsyncSession) -> None:
        """Validate that slug is unique within parent scope.

        Args:
            db: Database session

        Raises:
            ValueError: If slug is not unique within parent
        """
        # Build query to check for duplicate slug
        query = select(CategoricalPattern).where(
            CategoricalPattern.slug == self.slug,
            CategoricalPattern.parent_id == self.parent_id,
        )
        
        # Only exclude self if we have an id (not a new instance)
        if self.id:
            query = query.where(CategoricalPattern.id != self.id)

        result = await db.execute(query)
        existing = result.scalar_one_or_none()

        if existing:
            raise ValueError("Slug must be unique within parent")

    async def get_ancestors(self, db: AsyncSession) -> list["CategoricalPattern"]:
        """Get all ancestors of this category from closest to root.
        
        Note: For deep hierarchies (>5 levels), consider optimizing with CTE queries.

        Args:
            db: Database session

        Returns:
            List of ancestor categories ordered from parent to root
        """
        ancestors = []
        current_parent_id = self.parent_id

        while current_parent_id:
            query = select(CategoricalPattern).where(
                CategoricalPattern.id == current_parent_id
            )
            result = await db.execute(query)
            parent = result.scalar_one_or_none()

            if parent:
                ancestors.append(parent)
                current_parent_id = parent.parent_id
            else:
                break

        return ancestors

    async def get_descendants(self, db: AsyncSession) -> list["CategoricalPattern"]:
        """Get all descendants of this category.
        
        Note: For deep hierarchies (>5 levels), consider optimizing with CTE queries
        for better performance.

        Args:
            db: Database session

        Returns:
            List of all descendant categories
        """
        descendants = []

        # Get direct children
        query = select(CategoricalPattern).where(
            CategoricalPattern.parent_id == self.id
        )
        result = await db.execute(query)
        children = result.scalars().all()

        # Recursively get descendants
        for child in children:
            descendants.append(child)
            child_descendants = await child.get_descendants(db)
            descendants.extend(child_descendants)

        return descendants

    async def get_siblings(self, db: AsyncSession) -> list["CategoricalPattern"]:
        """Get siblings (categories with same parent) excluding self.

        Args:
            db: Database session

        Returns:
            List of sibling categories
        """
        query = select(CategoricalPattern).where(
            CategoricalPattern.parent_id == self.parent_id,
        )
        
        # Only exclude self if we have an id
        if self.id:
            query = query.where(CategoricalPattern.id != self.id)

        result = await db.execute(query)
        return list(result.scalars().all())
