"""Example demonstrating pattern composition in Pattern Stack.

This example shows how patterns can be composed independently rather than
through inheritance, allowing for flexible combinations based on needs.

Pattern Stack's composition approach enables:
- Mix-and-match functionality based on domain requirements
- Clean separation of concerns between different capabilities
- Flexible architecture that evolves with business needs
- Zero-configuration pattern discovery and integration
"""

from decimal import Decimal
from typing import ClassVar
from uuid import uuid4

from pattern_stack.atoms.patterns import (
    CatalogPattern,
    CategoricalPattern,
    EventPattern,
    RelationalPattern,
)


# Example 1: Simple Catalog (no state management)
class SimpleCatalog(CatalogPattern):
    """A basic inventory item without state management.

    Use this when you need inventory tracking but don't require
    lifecycle states (draft, active, discontinued, etc.).
    Perfect for simple catalogs, basic inventory systems.
    """

    class Pattern:
        entity = "simple_catalog"
        reference_prefix = "CAT"

        # Enable change tracking for inventory audits
        track_changes = True


# Example 2: Stateful Product (Catalog + EventPattern)
class Product(CatalogPattern, EventPattern):
    """A product with both inventory management and state transitions.

    This composition combines:
    - CatalogPattern: Stock tracking, pricing, availability calculation
    - EventPattern: Lifecycle states, transitions, event emission

    Perfect for e-commerce products, rental items, or any inventory
    that needs to track both availability AND lifecycle states.
    """

    class Pattern:
        entity = "product"
        reference_prefix = "PROD"

        # Define states for the product lifecycle
        # Each pattern contributes its own configuration seamlessly
        states: ClassVar = {
            "draft": ["published", "discontinued"],  # Initial creation state
            "published": ["out_of_stock", "discontinued"],  # Live on site
            "out_of_stock": ["published", "discontinued"],  # Temporarily unavailable
            "discontinued": [],  # Terminal state - no longer sold
        }
        initial_state = "draft"

        # Configuration from both patterns coexists naturally
        track_changes = True  # From CatalogPattern - track inventory changes
        emit_state_transitions = True  # From EventPattern - emit state change events
        change_retention = "365d"  # Keep change history for 1 year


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
    """Show how composed patterns work with detailed examples."""
    print("=== Pattern Composition Demonstration ===\n")

    # Example 1: Simple catalog - just inventory tracking
    print("1. Simple Inventory (CatalogPattern only)")
    simple_item = SimpleCatalog(
        name="Basic Widget",
        sku="WIDGET-001",
        stock_quantity=100,
        reserved_quantity=15,  # 15 units reserved for pending orders
        base_price=Decimal("19.99"),
        minimum_stock=20,  # Reorder when stock hits 20
    )
    print(f"   Item: {simple_item.name} (SKU: {simple_item.sku})")
    print(
        f"   Stock: {simple_item.stock_quantity}, Reserved: {simple_item.reserved_quantity}"
    )
    print(f"   Available: {simple_item.available_quantity}")
    print(f"   Low stock? {simple_item.is_low_stock()}")
    print("   Note: No state management - purely inventory focused\n")

    # Example 2: Stateful product - inventory + lifecycle states
    print("2. E-commerce Product (CatalogPattern + EventPattern)")
    product = Product(
        name="Premium Widget",
        sku="PREM-001",
        stock_quantity=50,
        reserved_quantity=5,
        base_price=Decimal("99.99"),
        sale_price=Decimal("79.99"),  # On sale!
        cost_price=Decimal("45.00"),
        minimum_stock=10,
        weight=Decimal("1.25"),  # kg
        dimensions={"length": 20, "width": 15, "height": 8},  # cm
    )

    print(f"   Product: {product.name}")
    print(f"   Initial state: {product.state}")
    print(f"   Available inventory: {product.available_quantity} units")
    print(f"   Pricing: Base ${product.base_price}, Sale ${product.sale_price}")

    # Demonstrate state transitions
    product.transition_to("published")
    print(f"   After publishing: {product.state}")
    print("   Now customers can purchase this item\n")

    # Example 3: Bulk operations demonstration
    print("3. Bulk Stock Operations")
    print("   Simulating bulk inventory updates...")

    # Mock bulk update data (normally from warehouse system)
    bulk_updates = [
        {"sku": "WIDGET-001", "stock_quantity": 150},
        {"sku": "PREM-001", "stock_quantity": 75},
    ]

    print(f"   Updating {len(bulk_updates)} items:")
    for update in bulk_updates:
        print(f"   - {update['sku']}: {update['stock_quantity']} units")
    print("   (In production, use CatalogPattern.bulk_update_stock())\n")

    # Example 4: Stock metrics and reporting
    print("4. Stock Metrics for Business Intelligence")
    metrics = product.get_stock_metrics()
    print(f"   SKU: {metrics['sku']}")
    print(f"   Stock Status: {metrics['stock_status']}")
    print(f"   Total Stock: {metrics['total_stock']}")
    print(f"   Available: {metrics['available_stock']}")
    print(f"   Reserved Ratio: {metrics['reserved_ratio'] * 100:.1f}%")
    print(f"   Needs Reorder: {metrics['needs_reorder']}")
    if metrics["inventory_value"]:
        print(f"   Inventory Value: ${metrics['inventory_value']:.2f}")
    print()

    # Example 5: Advanced composition capabilities
    print("5. Pattern Composition Benefits")
    category = ProductCategory(name="Electronics", slug="electronics")
    print(f"   Category: {category.name} (state: {category.state})")
    category.transition_to("active")
    print(f"   Activated category: {category.state}")

    membership = Membership(
        entity_a_type="User",
        entity_a_id="user-123",
        entity_b_type="Organization",
        entity_b_id="org-456",
        relationship_type="member",
    )
    print(f"   Membership: {membership.relationship_type} (state: {membership.state})")
    membership.transition_to("active")
    print(f"   Approved membership: {membership.state}")

    print("\n=== Composition Architecture Benefits ===")
    print("✓ CatalogPattern alone: Simple inventory tracking")
    print("✓ + EventPattern: Add lifecycle states and transitions")
    print("✓ + TemporalPattern: Add time-based features (future)")
    print("✓ + CustomPattern: Add domain-specific behaviors")
    print("\nEach pattern contributes orthogonal capabilities:")
    print("- No feature conflicts or inheritance complexity")
    print("- Pick exactly the functionality you need")
    print("- Clean separation of concerns")
    print("- Easy to test and maintain individual capabilities")


async def demonstrate_audit_trails():
    """Show advanced inventory operations with audit trails."""
    print("\n=== Advanced Inventory Operations ===\n")

    # Create a product with full inventory details
    product = Product(
        name="Professional Camera",
        sku="CAM-PRO-2024",
        stock_quantity=25,
        reserved_quantity=3,
        base_price=Decimal("1299.99"),
        cost_price=Decimal("750.00"),
        minimum_stock=5,
        weight=Decimal("1.85"),
        dimensions={"length": 24, "width": 18, "height": 12},
    )

    print("1. Stock Adjustment with Audit Trail")
    print(f"   Before: {product.stock_quantity} units in stock")

    # Simulate receiving new inventory with full audit context
    user_id = uuid4()  # Would be actual user ID from session
    await product.adjust_stock(
        quantity_delta=15,  # Received 15 new units
        reason="New shipment received from supplier",
        user_id=user_id,
        metadata={
            "shipment_id": "SHIP-2024-0087",
            "supplier": "TechCorp Distributors",
            "received_by": "John Warehouse",
            "quality_check": "passed",
            "expiry_date": None,  # Cameras don't expire
        },
    )
    print(f"   After receiving shipment: {product.stock_quantity} units")
    print("   📝 Audit event generated: catalog.stock_adjusted")

    # Simulate damage adjustment
    await product.adjust_stock(
        quantity_delta=-2,  # 2 units damaged
        reason="Units damaged during inspection",
        user_id=user_id,
        metadata={
            "damage_report": "DMG-2024-0012",
            "damage_type": "cosmetic_scratches",
            "inspector": "Sarah Quality",
            "disposal_method": "return_to_supplier",
        },
    )
    print(f"   After damage report: {product.stock_quantity} units")
    print("   📝 Audit event generated: catalog.stock_adjusted")

    print("\n2. Stock Reservation System")
    # Reserve stock for an order
    order_id = "ORD-2024-5429"
    success = await product.reserve_stock(quantity=2, reference=f"ORDER-{order_id}")

    if success:
        print(f"   ✅ Reserved 2 units for order {order_id}")
        print(f"   Available stock now: {product.available_quantity} units")
        print("   📝 Audit event generated: catalog.stock_reserved")
    else:
        print("   ❌ Could not reserve stock - insufficient inventory")

    print("\n3. Business Intelligence Metrics")
    metrics = product.get_stock_metrics()

    print(f"   📊 Stock Health Report for {metrics['sku']}:")
    print(f"   Status: {metrics['stock_status'].upper()}")
    print(f"   Total Inventory: {metrics['total_stock']} units")
    print(f"   Available for Sale: {metrics['available_stock']} units")
    print(f"   Reservation Rate: {metrics['reserved_ratio'] * 100:.1f}%")
    print(f"   Inventory Value: ${metrics['inventory_value']:.2f}")

    if metrics["needs_reorder"]:
        print(
            f"   ⚠️  REORDER ALERT: Suggest ordering {metrics['reorder_quantity']} units"
        )
    else:
        print("   ✅ Stock levels adequate")

    print("\n4. Pattern Composition in Action")
    print("   This single Product instance provides:")
    print("   📦 Inventory Management (from CatalogPattern)")
    print("     - Stock levels, reservations, pricing")
    print("     - Physical properties, categorization")
    print("     - Bulk operations, low stock detection")
    print("   🔄 Lifecycle States (from EventPattern)")
    print("     - Draft → Published → Out of Stock transitions")
    print("     - State-based business logic")
    print("     - Event emission for state changes")
    print("   📈 Change Tracking (from both patterns)")
    print("     - Complete audit trail of all changes")
    print("     - User context and metadata capture")
    print("     - Configurable retention policies")


if __name__ == "__main__":
    print("Running Pattern Composition Examples...\n")

    # Synchronous examples
    demonstrate_composition()

    # Asynchronous examples (commented out since we don't have DB)
    print("\n" + "=" * 50)
    print("Note: Advanced audit trail examples require database connection")
    print("To run with full functionality:")
    print("  - Set up PostgreSQL database")
    print("  - Configure database connection")
    print("  - Run: asyncio.run(demonstrate_audit_trails())")
    print("=" * 50)
