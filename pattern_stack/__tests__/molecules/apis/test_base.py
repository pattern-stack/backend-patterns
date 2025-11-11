"""Test API facade base classes.

This module tests the EntityAPIBase and SchemaBasedAPIBase classes that will be
implemented in molecules/apis/base.py (BE-131).

These base classes provide:
- EntityAPIBase: Abstract base for entity API facades
- SchemaBasedAPIBase: Permission-aware schema selection and serialization

The tests define the expected behavior for API facades that handle
field-level permissions and schema-based response serialization.

NOTE: These are TDD tests - they will be skipped until implementation exists.
Full test suite will be completed alongside implementation in BE-131.
"""

from __future__ import annotations

import pytest

# Note: These imports will fail until BE-131 is implemented
try:
    from pattern_stack.molecules.apis.base import (  # noqa: F401
        EntityAPIBase,
        SchemaBasedAPIBase,
    )

    API_BASE_AVAILABLE = True
except ImportError:
    API_BASE_AVAILABLE = False

pytestmark = pytest.mark.skipif(
    not API_BASE_AVAILABLE,
    reason="molecules/apis/base.py not yet implemented (BE-131)",
)


@pytest.mark.unit
class TestEntityAPIBase:
    """Test EntityAPIBase abstract class."""

    def test_cannot_instantiate_directly(self):
        """EntityAPIBase is abstract and cannot be instantiated."""
        # Will be implemented in BE-131
        pytest.skip("Full test suite pending BE-131 implementation")


@pytest.mark.unit
class TestSchemaBasedAPIBase:
    """Test SchemaBasedAPIBase functionality."""

    def test_schema_selection_public_viewer(self):
        """Public viewer gets public schema."""
        # Will be implemented in BE-131
        pytest.skip("Full test suite pending BE-131 implementation")
