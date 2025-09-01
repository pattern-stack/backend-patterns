"""Concrete pattern implementations for testing.

Since base patterns are now abstract, we need concrete implementations
for testing. These are shared across all pattern tests.
"""

from sqlalchemy import Index, UniqueConstraint

from pattern_stack.atoms.patterns import (
    CatalogPattern as BaseCatalogPattern,
)
from pattern_stack.atoms.patterns import (
    CategoricalPattern as BaseCategoricalPattern,
)
from pattern_stack.atoms.patterns import (
    RelationalPattern as BaseRelationalPattern,
)


class TestCatalogPattern(BaseCatalogPattern):
    """Concrete implementation of CatalogPattern for testing."""

    __tablename__ = "test_catalog_items"

    # Add the table constraints that were removed from the abstract pattern
    __table_args__ = (
        UniqueConstraint("sku", name="uq_catalog_sku"),
        Index("ix_catalog_low_stock", "stock_quantity", "minimum_stock"),
        Index("ix_catalog_category", "category_id", "stock_quantity"),
    )


class TestCategoricalPattern(BaseCategoricalPattern):
    """Concrete implementation of CategoricalPattern for testing."""

    __tablename__ = "test_categories"


class TestRelationalPattern(BaseRelationalPattern):
    """Concrete implementation of RelationalPattern for testing."""

    __tablename__ = "test_relations"

    # Add the table constraints that were removed from the abstract pattern
    __table_args__ = (
        UniqueConstraint(
            "entity_a_type",
            "entity_a_id",
            "entity_b_type",
            "entity_b_id",
            "relationship_type",
            name="uq_relationship_tuple",
        ),
        Index("ix_entity_a", "entity_a_type", "entity_a_id"),
        Index("ix_entity_b", "entity_b_type", "entity_b_id"),
        Index("ix_relationship_type", "relationship_type"),
    )
