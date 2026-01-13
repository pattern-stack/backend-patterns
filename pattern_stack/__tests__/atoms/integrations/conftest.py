"""Fixtures for integrations subsystem tests."""

from __future__ import annotations

from typing import ClassVar
from uuid import uuid4

import pytest

from pattern_stack.atoms.integrations import IntegrationMixin
from pattern_stack.atoms.patterns import BasePattern, Field

# Import shared database fixtures (PostgreSQL via testcontainers)
# Full fixture chain: postgres_container -> database_url -> async_engine -> db
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
    db,
)
from pattern_stack.testing.fixtures.postgres import postgres_container  # noqa: F401


# Test model with IntegrationMixin
class TestContact(BasePattern, IntegrationMixin):
    """Test model for integration tests."""

    __tablename__ = "test_contacts_integration"
    __table_args__: ClassVar[dict] = {"extend_existing": True}

    name = Field(str, required=True, max_length=100)
    email = Field(str, max_length=255)


class TestDeal(BasePattern, IntegrationMixin):
    """Another test model to verify entity_type differentiation."""

    __tablename__ = "test_deals_integration"
    __table_args__: ClassVar[dict] = {"extend_existing": True}

    title = Field(str, required=True, max_length=200)
    value = Field(int, default=0)


@pytest.fixture
def test_contact_id() -> str:
    """Generate a unique ID for test contacts."""
    return str(uuid4())


@pytest.fixture
def test_contact(test_contact_id: str) -> TestContact:
    """Create a test contact instance."""
    contact = TestContact(name="John Doe", email="john@example.com")
    # Manually set ID for testing (normally set by DB)
    object.__setattr__(contact, "id", uuid4())
    return contact


@pytest.fixture
def test_deal() -> TestDeal:
    """Create a test deal instance."""
    deal = TestDeal(title="Big Deal", value=10000)
    object.__setattr__(deal, "id", uuid4())
    return deal
