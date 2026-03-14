from decimal import Decimal
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin

class CatalogPattern(ReferenceNumberMixin, BasePattern):
    __abstract__: bool

    # Field length constants
    MAX_NAME_LENGTH: ClassVar[int]
    MAX_SKU_LENGTH: ClassVar[int]
    MAX_DESCRIPTION_LENGTH: ClassVar[int]

    # Inventory constants
    REORDER_BUFFER: ClassVar[int]

    class Pattern:
        entity: str = ...
        reference_prefix: str = ...
        track_changes: bool = ...
        change_retention: str = ...
        track_changes_exclude: ClassVar[list[str]] = ...

    # Catalog identification fields
    name: str
    sku: str
    description: str | None

    # Inventory management fields
    stock_quantity: int
    reserved_quantity: int
    minimum_stock: int

    # Pricing structure fields
    base_price: Decimal | None
    sale_price: Decimal | None
    cost_price: Decimal | None

    # Catalog organization fields
    category_id: UUID | None
    tags: list[Any]

    # Physical properties fields
    weight: Decimal | None
    dimensions: dict[str, float] | None

    # Optimistic locking support
    version: int

    def __init__(self, **kwargs: Any) -> None: ...
    @property
    def available_quantity(self) -> int: ...
    def is_low_stock(self) -> bool: ...
    def _validate_stock_quantities(self, stock_qty: int, reserved_qty: int) -> None: ...
    def _validate_prices(
        self, base_price: Decimal | None, sale_price: Decimal | None
    ) -> None: ...
    def _validate_dimensions(self, dimensions: dict[str, float] | None) -> None: ...
    def validate(self) -> None: ...
    @classmethod
    async def bulk_update_stock(
        cls, db: AsyncSession, updates: list[dict[str, Any]]
    ) -> dict[str, Any]: ...
    def adjust_stock(self, quantity_delta: int) -> None: ...
    @classmethod
    async def find_low_stock_items(
        cls, db: AsyncSession, include_out_of_stock: bool = True
    ) -> list[CatalogPattern]: ...
    @classmethod
    async def find_by_category(
        cls, db: AsyncSession, category_id: UUID, only_available: bool = False
    ) -> list[CatalogPattern]: ...
    def reserve_stock(self, quantity: int) -> bool: ...
    def get_stock_metrics(self) -> dict[str, Any]: ...
