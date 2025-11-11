"""Helper functions for API facade test data generation."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from faker import Faker

fake = Faker()


def create_test_user_data() -> dict[str, Any]:
    """Create realistic test user data for permission tests.

    Returns:
        Dictionary with all user fields at different permission levels
    """
    return {
        "id": uuid4(),
        "email": fake.email(),
        "name": fake.name(),
        "phone": fake.phone_number(),
        "address": fake.address().replace("\n", ", "),
        "ssn": fake.ssn(),
        "credit_score": fake.random_int(min=300, max=850),
        "internal_notes": fake.text(max_nb_chars=200),
    }


def create_test_product_data() -> dict[str, Any]:
    """Create realistic test product data.

    Returns:
        Dictionary with product fields at different permission levels
    """
    base_price = fake.random_int(min=10, max=1000)
    return {
        "id": uuid4(),
        "name": fake.catch_phrase(),
        "description": fake.text(max_nb_chars=100),
        "price": float(base_price),
        "cost": float(base_price * 0.6),  # 40% margin
        "supplier_id": uuid4(),
        "internal_sku": f"SKU-{fake.random_int(min=10000, max=99999)}",
    }


def create_test_users_batch(count: int = 10) -> list[dict[str, Any]]:
    """Create batch of test user data.

    Args:
        count: Number of users to create

    Returns:
        List of user dictionaries
    """
    return [create_test_user_data() for _ in range(count)]


def create_test_products_batch(count: int = 10) -> list[dict[str, Any]]:
    """Create batch of test product data.

    Args:
        count: Number of products to create

    Returns:
        List of product dictionaries
    """
    return [create_test_product_data() for _ in range(count)]


def create_viewer_context(
    role: str = "public",
    user_id: str | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Create viewer context for permission testing.

    Args:
        role: Viewer role (public, owner, admin, internal)
        user_id: Optional user ID
        **kwargs: Additional context fields

    Returns:
        Viewer context dictionary
    """
    context = {"role": role, "user_id": user_id}
    context.update(kwargs)
    return context
