"""CatalogPattern for inventory and resource management.

CatalogPattern provides base functionality for any entity that represents
items in a catalog or inventory system, including products, services,
equipment, and digital assets with availability tracking.

This pattern focuses purely on inventory management. It can be composed
with EventPattern for state management, TemporalPattern for scheduling,
or used standalone for simple catalogs.
"""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import JSON, Integer, Numeric, String, select
from sqlalchemy.ext.asyncio import AsyncSession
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

    __abstract__ = True  # CatalogPattern is meant to be inherited, not used directly

    # Field length constants
    MAX_NAME_LENGTH = 255
    MAX_SKU_LENGTH = 100
    MAX_DESCRIPTION_LENGTH = 2000

    # Inventory constants
    REORDER_BUFFER = 10  # Default buffer for reorder calculations

    # Table constraints should be defined in concrete implementations
    # since this is now an abstract pattern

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

    # Optimistic locking support
    version: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Version for optimistic concurrency control",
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
        self._validate_stock_quantities(stock_qty, reserved_qty)

        # Validate prices
        base_price = kwargs.get("base_price")
        sale_price = kwargs.get("sale_price")
        self._validate_prices(base_price, sale_price)

        # Validate dimensions
        dimensions = kwargs.get("dimensions")
        self._validate_dimensions(dimensions)

        # Reference number will be generated via ensure_reference_number(db)

        # Set defaults
        if "stock_quantity" not in kwargs:
            kwargs["stock_quantity"] = 0
        if "reserved_quantity" not in kwargs:
            kwargs["reserved_quantity"] = 0
        if "minimum_stock" not in kwargs:
            kwargs["minimum_stock"] = 0
        if "tags" not in kwargs:
            kwargs["tags"] = []
        if "version" not in kwargs:
            kwargs["version"] = 0

        super().__init__(**kwargs)

    async def _generate_reference_number(self, session: Any) -> str:
        """Generate a reference number using DB-backed sequence (BE-65)."""
        pattern_config = getattr(self.__class__, "Pattern", None)
        prefix = (
            getattr(pattern_config, "reference_prefix", "SKU")
            if pattern_config
            else "SKU"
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

    def _validate_stock_quantities(self, stock_qty: int, reserved_qty: int) -> None:
        """Validate stock quantity constraints.

        Args:
            stock_qty: Stock quantity to validate
            reserved_qty: Reserved quantity to validate

        Raises:
            ValueError: If validation fails
        """
        if stock_qty < 0:
            raise ValueError("stock_quantity cannot be negative")
        if reserved_qty < 0:
            raise ValueError("reserved_quantity cannot be negative")
        if reserved_qty > stock_qty:
            raise ValueError("reserved_quantity cannot exceed stock_quantity")

    def _validate_prices(
        self, base_price: Decimal | None, sale_price: Decimal | None
    ) -> None:
        """Validate price constraints.

        Args:
            base_price: Base price to validate
            sale_price: Sale price to validate

        Raises:
            ValueError: If validation fails
        """
        if (
            base_price is not None
            and sale_price is not None
            and sale_price > base_price
        ):
            raise ValueError("sale_price cannot exceed base_price")

    def _validate_dimensions(self, dimensions: dict[str, float] | None) -> None:
        """Validate dimensions field structure.

        Args:
            dimensions: Dimensions dictionary to validate

        Raises:
            ValueError: If dimensions contains invalid keys
        """
        if dimensions:
            valid_keys = {"length", "width", "height"}
            provided_keys = set(dimensions.keys())
            if not provided_keys.issubset(valid_keys):
                invalid_keys = provided_keys - valid_keys
                raise ValueError(
                    f"Invalid dimension keys: {invalid_keys}. "
                    f"Valid keys are: {valid_keys}"
                )

    def validate(self) -> None:
        """Validate the catalog pattern instance.

        Performs validation including:
        - Stock quantity constraints
        - Price relationships

        Raises:
            ValueError: If validation fails
        """
        # Validate stock quantities
        self._validate_stock_quantities(self.stock_quantity, self.reserved_quantity)

        # Validate prices
        self._validate_prices(self.base_price, self.sale_price)

    @classmethod
    async def bulk_update_stock(
        cls, db: AsyncSession, updates: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Efficiently update stock for multiple items.

        Args:
            db: Database session
            updates: List of dicts with 'sku' and 'stock_quantity'

        Returns:
            Dictionary with:
                - 'updated': List of successfully updated items
                - 'not_found': List of SKUs that don't exist
                - 'failed': List of dicts with SKU and error reason

        Raises:
            ValueError: If updates contain invalid format
        """
        if not updates:
            return {"updated": [], "not_found": [], "failed": []}

        # Validate updates format
        for update in updates:
            if "sku" not in update:
                raise ValueError("Each update must contain 'sku' field")
            if "stock_quantity" not in update:
                raise ValueError("Each update must contain 'stock_quantity' field")
            if update["stock_quantity"] < 0:
                raise ValueError("stock_quantity cannot be negative")

        # Get all SKUs to update
        skus = [update["sku"] for update in updates]

        # Fetch existing items in batch
        result = await db.execute(select(cls).where(cls.sku.in_(skus)))
        items = result.scalars().all()

        # Create SKU to item mapping
        sku_to_item = {item.sku: item for item in items}

        # Track results
        updated_items = []
        not_found = []
        failed = []

        # Update stock quantities
        for update in updates:
            sku = update["sku"]
            new_stock = update["stock_quantity"]

            if sku not in sku_to_item:
                not_found.append(sku)
                continue

            item = sku_to_item[sku]

            # Validate reserved doesn't exceed new stock
            if item.reserved_quantity > new_stock:
                failed.append(
                    {
                        "sku": sku,
                        "reason": f"Reserved quantity ({item.reserved_quantity}) would exceed new stock ({new_stock})",
                    }
                )
                continue

            item.stock_quantity = new_stock
            item.version += 1  # Increment version for optimistic locking
            updated_items.append(item)

        # Commit all changes at once
        if updated_items:
            await db.commit()

        return {"updated": updated_items, "not_found": not_found, "failed": failed}

    def adjust_stock(self, quantity_delta: int) -> None:
        """Adjust stock quantity by the specified amount.

        Args:
            quantity_delta: Amount to adjust stock by (positive or negative)

        Raises:
            ValueError: If adjustment would result in invalid state

        Note:
            For audit trails, compose with EventPattern and track changes
            through the change tracking system or emit custom events.
        """
        new_stock = self.stock_quantity + quantity_delta

        # Validate the adjustment
        if new_stock < 0:
            raise ValueError(
                f"Stock adjustment would result in negative stock: {new_stock}"
            )

        if new_stock < self.reserved_quantity:
            raise ValueError(
                f"Stock adjustment would result in stock ({new_stock}) "
                f"less than reserved quantity ({self.reserved_quantity})"
            )

        # Update stock - change tracking handles audit automatically
        self.stock_quantity = new_stock

    @classmethod
    async def find_low_stock_items(
        cls, db: AsyncSession, include_out_of_stock: bool = True
    ) -> list["CatalogPattern"]:
        """Find all items at or below minimum stock levels.

        Args:
            db: Database session
            include_out_of_stock: Include items with zero stock

        Returns:
            List of low stock items
        """
        query = select(cls).where(cls.stock_quantity <= cls.minimum_stock)

        if not include_out_of_stock:
            query = query.where(cls.stock_quantity > 0)

        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def find_by_category(
        cls, db: AsyncSession, category_id: UUID, only_available: bool = False
    ) -> list["CatalogPattern"]:
        """Find all items in a specific category.

        Args:
            db: Database session
            category_id: Category ID to filter by
            only_available: Only return items with stock > reserved

        Returns:
            List of catalog items in the category
        """
        query = select(cls).where(cls.category_id == category_id)

        if only_available:
            query = query.where(cls.stock_quantity > cls.reserved_quantity)

        result = await db.execute(query)
        return list(result.scalars().all())

    def reserve_stock(self, quantity: int) -> bool:
        """Reserve stock for an order/operation.

        Args:
            quantity: Amount of stock to reserve

        Returns:
            True if reservation was successful, False if insufficient stock

        Raises:
            ValueError: If quantity is invalid

        Note:
            BasePattern automatically tracks the reserved_quantity change.
            For linking reservations to orders, use RelationalPattern.
        """
        if quantity <= 0:
            raise ValueError("Reservation quantity must be positive")

        if self.available_quantity < quantity:
            return False

        # Update reserved quantity - BasePattern tracks this change automatically
        self.reserved_quantity += quantity
        return True

    def get_stock_metrics(self) -> dict[str, Any]:
        """Get comprehensive stock metrics for reporting.

        Returns:
            Dictionary containing stock metrics and status
        """
        total_stock = self.stock_quantity or 0
        reserved_stock = self.reserved_quantity or 0
        available_stock = self.available_quantity
        minimum_stock = self.minimum_stock or 0

        # Calculate stock ratios
        reserved_ratio = (reserved_stock / total_stock) if total_stock > 0 else 0.0
        availability_ratio = (available_stock / total_stock) if total_stock > 0 else 0.0

        # Determine stock status
        if total_stock == 0:
            stock_status = "out_of_stock"
        elif available_stock <= 0:
            stock_status = "fully_reserved"
        elif total_stock <= minimum_stock:
            stock_status = "low_stock"
        elif available_stock <= minimum_stock:
            stock_status = "low_available"
        else:
            stock_status = "adequate"

        # Calculate financial metrics if prices are available
        inventory_value = None
        if self.cost_price:
            inventory_value = float(self.cost_price) * total_stock

        return {
            # Basic stock levels
            "total_stock": total_stock,
            "reserved_stock": reserved_stock,
            "available_stock": available_stock,
            "minimum_stock": minimum_stock,
            # Ratios and percentages
            "reserved_ratio": round(reserved_ratio, 3),
            "availability_ratio": round(availability_ratio, 3),
            # Status indicators
            "stock_status": stock_status,
            "is_low_stock": self.is_low_stock(),
            "has_available_stock": available_stock > 0,
            # Reorder indicators
            "needs_reorder": total_stock <= minimum_stock,
            "reorder_quantity": max(
                0, minimum_stock - total_stock + self.REORDER_BUFFER
            ),
            # Financial data
            "inventory_value": inventory_value,
            # Item identification
            "sku": self.sku,
            "name": self.name,
        }
