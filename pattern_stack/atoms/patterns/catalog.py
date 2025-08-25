"""CatalogPattern for inventory and resource management.

CatalogPattern provides base functionality for any entity that represents
items in a catalog or inventory system, including products, services,
equipment, and digital assets with availability tracking.

This pattern focuses purely on inventory management. It can be composed
with EventPattern for state management, TemporalPattern for scheduling,
or used standalone for simple catalogs.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import JSON, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.base import BasePattern


class CatalogPattern(BasePattern):
    """Pattern for inventory and resource management.

    CatalogPattern extends BasePattern to provide functionality for:
    - Inventory management with stock tracking
    - Available quantity calculation (stock - reserved)
    - Pricing structure with Decimal support
    - Category organization and tagging
    - Physical properties tracking

    Example:
        >>> catalog_item = CatalogPattern(
        ...     name="Laptop Pro",
        ...     sku="LAPTOP-001",
        ...     stock_quantity=50,
        ...     reserved_quantity=10,
        ...     base_price=Decimal("1299.99")
        ... )
        >>> assert catalog_item.available_quantity == 40

        >>> # Compose with EventPattern for state management
        >>> class Product(CatalogPattern, EventPattern):
        ...     class Pattern:
        ...         states = {"available": ["out_of_stock"], ...}
    """

    __tablename__ = "catalog_items"

    # Field length constants
    MAX_NAME_LENGTH = 255
    MAX_SKU_LENGTH = 100
    MAX_DESCRIPTION_LENGTH = 2000

    # Add unique constraint for SKU
    __table_args__ = (UniqueConstraint("sku", name="uq_catalog_sku"),)

    # Pattern configuration
    class Pattern:
        """Configuration for CatalogPattern."""

        entity = "catalog_item"
        reference_prefix = "SKU"

        # Change tracking
        track_changes = True
        change_retention = "365d"
        track_changes_exclude: ClassVar[list[str]] = ["updated_at"]

    # Reference number for tracking
    reference_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        comment="Unique reference number",
    )

    # Catalog identification fields
    name: Mapped[str] = mapped_column(
        String(MAX_NAME_LENGTH), nullable=False, index=True, comment="Item name"
    )

    sku: Mapped[str] = mapped_column(
        String(MAX_SKU_LENGTH),
        unique=True,
        nullable=False,
        index=True,
        comment="Stock Keeping Unit",
    )

    description: Mapped[str | None] = mapped_column(
        String(MAX_DESCRIPTION_LENGTH), nullable=True, comment="Item description"
    )

    # Inventory management fields
    stock_quantity: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, index=True, comment="Current stock level"
    )

    reserved_quantity: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="Items reserved but not sold"
    )

    minimum_stock: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="Reorder threshold"
    )

    # Pricing structure fields
    base_price: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True, comment="Base price"
    )

    sale_price: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True, comment="Sale price (if on sale)"
    )

    cost_price: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True, comment="Cost price for margin calculation"
    )

    # Catalog organization fields
    category_id: Mapped[UUID | None] = mapped_column(
        nullable=True, index=True, comment="Reference to CategoricalPattern"
    )

    tags: Mapped[list[str]] = mapped_column(
        JSON, default=list, nullable=False, comment="Tags for organization"
    )

    # Physical properties fields
    weight: Mapped[Decimal | None] = mapped_column(
        Numeric(8, 3), nullable=True, comment="Weight in kilograms"
    )

    dimensions: Mapped[dict[str, float] | None] = mapped_column(
        JSON, nullable=True, comment="Dimensions {length, width, height} in cm"
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize CatalogPattern with validation.

        Args:
            **kwargs: Field values for the catalog item

        Raises:
            ValueError: If required fields are missing or invalid
        """
        # Validate required fields
        if "name" not in kwargs:
            raise ValueError("name is required")
        if "sku" not in kwargs:
            raise ValueError("sku is required")

        # Validate field lengths
        if len(kwargs.get("name", "")) > self.MAX_NAME_LENGTH:
            raise ValueError(f"name exceeds maximum length of {self.MAX_NAME_LENGTH}")

        if len(kwargs.get("sku", "")) > self.MAX_SKU_LENGTH:
            raise ValueError(f"sku exceeds maximum length of {self.MAX_SKU_LENGTH}")

        # Validate stock quantities
        stock_qty = kwargs.get("stock_quantity", 0)
        reserved_qty = kwargs.get("reserved_quantity", 0)

        if stock_qty < 0:
            raise ValueError("stock_quantity cannot be negative")
        if reserved_qty < 0:
            raise ValueError("reserved_quantity cannot be negative")
        if reserved_qty > stock_qty:
            raise ValueError("reserved_quantity cannot exceed stock_quantity")

        # Validate prices
        base_price = kwargs.get("base_price")
        sale_price = kwargs.get("sale_price")

        if (
            base_price is not None
            and sale_price is not None
            and sale_price > base_price
        ):
            raise ValueError("sale_price cannot exceed base_price")

        # Generate reference number if not provided
        if "reference_number" not in kwargs:
            kwargs["reference_number"] = self._generate_reference_number()

        # Set defaults
        if "stock_quantity" not in kwargs:
            kwargs["stock_quantity"] = 0
        if "reserved_quantity" not in kwargs:
            kwargs["reserved_quantity"] = 0
        if "minimum_stock" not in kwargs:
            kwargs["minimum_stock"] = 0
        if "tags" not in kwargs:
            kwargs["tags"] = []

        super().__init__(**kwargs)

    def _generate_reference_number(self) -> str:
        """Generate a reference number with SKU prefix.

        Returns:
            Reference number like SKU-2024-ABC123
        """
        now = datetime.now(UTC)
        unique_id = uuid.uuid4().hex[:6].upper()
        return f"SKU-{now.year}-{unique_id}"

    @property
    def available_quantity(self) -> int:
        """Calculate available quantity (stock minus reserved).

        Returns:
            Available quantity for sale
        """
        stock = self.stock_quantity if self.stock_quantity is not None else 0
        reserved = self.reserved_quantity if self.reserved_quantity is not None else 0
        return stock - reserved

    def is_low_stock(self) -> bool:
        """Check if item is low on stock.

        Returns:
            True if available quantity is at or below minimum stock
        """
        min_stock = self.minimum_stock if self.minimum_stock is not None else 0
        return self.available_quantity <= min_stock

    def validate(self) -> None:
        """Validate the catalog pattern instance.

        Performs validation including:
        - Stock quantity constraints
        - Price relationships

        Raises:
            ValueError: If validation fails
        """
        # Validate stock quantities
        if self.stock_quantity < 0:
            raise ValueError("stock_quantity cannot be negative")
        if self.reserved_quantity < 0:
            raise ValueError("reserved_quantity cannot be negative")
        if self.reserved_quantity > self.stock_quantity:
            raise ValueError("reserved_quantity cannot exceed stock_quantity")

        # Validate prices
        if (
            self.base_price is not None
            and self.sale_price is not None
            and self.sale_price > self.base_price
        ):
            raise ValueError("sale_price cannot exceed base_price")
