"""Reusable test fixtures and factories for API facade testing."""

from __future__ import annotations

from uuid import UUID, uuid4

from pattern_stack.atoms.patterns import Field
from pattern_stack.testing.patterns import pattern_factory


def create_test_user_model():
    """Create test user model with permission metadata for testing.

    This model includes fields at all visibility levels:
    - PUBLIC: email, name (visible to all)
    - OWNER: phone, address (visible to owner and above)
    - ADMIN: ssn, credit_score (visible to admin and internal)
    - INTERNAL: internal_notes (visible to internal only)
    """
    return pattern_factory(
        "TestUserPermissions",
        __tablename__="test_users_permissions",
        Pattern=type("Pattern", (), {"entity": "test_user"}),
        id=Field(UUID, primary_key=True, default=uuid4),
        email=Field(str, required=True),  # PUBLIC field
        name=Field(str, required=True),  # PUBLIC field
        phone=Field(str, nullable=True),  # OWNER field
        address=Field(str, nullable=True),  # OWNER field
        ssn=Field(str, nullable=True),  # ADMIN field
        credit_score=Field(int, nullable=True),  # ADMIN field
        internal_notes=Field(str, nullable=True),  # INTERNAL field
    )


def create_test_product_model():
    """Create test product model for testing.

    A simpler model for testing basic serialization and permissions.
    """
    return pattern_factory(
        "TestProduct",
        __tablename__="test_products_permissions",
        Pattern=type("Pattern", (), {"entity": "test_product"}),
        id=Field(UUID, primary_key=True, default=uuid4),
        name=Field(str, required=True),  # PUBLIC
        description=Field(str, nullable=True),  # PUBLIC
        price=Field(float, required=True),  # PUBLIC
        cost=Field(float, nullable=True),  # ADMIN
        supplier_id=Field(UUID, nullable=True),  # ADMIN
        internal_sku=Field(str, nullable=True),  # INTERNAL
    )


# Fixture instances for convenience
TestUserPermissions = create_test_user_model()
TestProduct = create_test_product_model()
