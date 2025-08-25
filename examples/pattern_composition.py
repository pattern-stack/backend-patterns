"""Example demonstrating pattern composition in Pattern Stack.

This example shows how patterns can be composed independently rather than
through inheritance, allowing for flexible combinations based on needs.
"""

from decimal import Decimal
from typing import ClassVar

from pattern_stack.atoms.patterns import (
    CatalogPattern,
    CategoricalPattern,
    EventPattern,
    RelationalPattern,
)


# Example 1: Simple Catalog (no state management)
class SimpleCatalog(CatalogPattern):
    """A basic inventory item without state management."""

    class Pattern:
        entity = "simple_catalog"
        reference_prefix = "CAT"


# Example 2: Stateful Product (Catalog + EventPattern)
class Product(CatalogPattern, EventPattern):
    """A product with both inventory management and state transitions."""

    class Pattern:
        entity = "product"
        reference_prefix = "PROD"

        # Define states for the product lifecycle
        states: ClassVar = {
            "draft": ["published", "discontinued"],
            "published": ["out_of_stock", "discontinued"],
            "out_of_stock": ["published", "discontinued"],
            "discontinued": [],  # Terminal state
        }
        initial_state = "draft"

        # Both patterns contribute their features
        track_changes = True
        emit_state_transitions = True


# Example 3: Category with State Management
class ProductCategory(CategoricalPattern, EventPattern):
    """A category that can be activated/deactivated with state management."""

    class Pattern:
        entity = "product_category"
        reference_prefix = "PCAT"

        states: ClassVar = {
            "draft": ["active", "archived"],
            "active": ["inactive", "archived"],
            "inactive": ["active", "archived"],
            "archived": [],  # Terminal state
        }
        initial_state = "draft"


# Example 4: Membership Relationship
class Membership(RelationalPattern, EventPattern):
    """A membership relationship with lifecycle states."""

    class Pattern:
        entity = "membership"
        reference_prefix = "MEM"

        states: ClassVar = {
            "pending": ["active", "rejected"],
            "active": ["suspended", "expired", "cancelled"],
            "suspended": ["active", "cancelled"],
            "expired": ["renewed"],
            "renewed": ["active"],
            "cancelled": [],
            "rejected": [],
        }
        initial_state = "pending"


# Example 5: Complex Composition (future when we have TemporalPattern)
# class Rental(CatalogPattern, EventPattern, TemporalPattern):
#     """A rental item with inventory, states, and time boundaries."""
#
#     class Pattern:
#         entity = "rental"
#         reference_prefix = "RENT"
#
#         # States from EventPattern
#         states = {...}
#
#         # Time boundaries from TemporalPattern
#         requires_dates = True
#
#         # Inventory from CatalogPattern
#         track_availability = True


def demonstrate_composition():
    """Show how composed patterns work."""

    # Simple catalog - just inventory
    simple_item = SimpleCatalog(
        name="Basic Widget",
        sku="WIDGET-001",
        stock_quantity=100,
        base_price=Decimal("19.99"),
    )
    print(
        f"Simple catalog: {simple_item.name}, Available: {simple_item.available_quantity}"
    )
    # Note: simple_item has no state management

    # Stateful product - inventory + states
    product = Product(
        name="Premium Widget",
        sku="PREM-001",
        stock_quantity=50,
        base_price=Decimal("99.99"),
    )
    print(f"Product state: {product.state}")
    product.transition_to("published")
    print(f"After publishing: {product.state}")

    # Category with states
    category = ProductCategory(name="Electronics", slug="electronics")
    print(f"Category state: {category.state}")
    category.transition_to("active")

    # Relationship with lifecycle
    membership = Membership(
        entity_a_type="User",
        entity_a_id="user-123",
        entity_b_type="Organization",
        entity_b_id="org-456",
        relationship_type="member",
    )
    print(f"Membership state: {membership.state}")
    membership.transition_to("active")

    print("\nComposition allows mixing patterns as needed!")
    print("- Use CatalogPattern alone for simple inventory")
    print("- Add EventPattern for state management")
    print("- Add TemporalPattern for time-based features")
    print("- Mix any combination that makes sense for your domain")


if __name__ == "__main__":
    demonstrate_composition()
