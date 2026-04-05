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

    # Add composite indexes (unique constraint on sku is already in Field definition)
    __table_args__ = (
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


class TestAliasedRelationalPattern(BaseRelationalPattern):
    """Concrete implementation with entity aliases for testing."""

    __tablename__ = "test_aliased_relations"

    class Pattern:
        entity = "aliased_relation"
        reference_prefix = "AR"
        track_changes = True
        entity_a_alias = "user"
        entity_b_alias = "project"
        entity_a_default_type = "user"
        entity_b_default_type = "project"
        default_relationship_type = "member"

    __table_args__ = (
        UniqueConstraint(
            "entity_a_type",
            "entity_a_id",
            "entity_b_type",
            "entity_b_id",
            "relationship_type",
            name="uq_aliased_relationship_tuple",
        ),
    )
