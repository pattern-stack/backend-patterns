"""Test enhanced pagination utilities.

This module tests enhanced pagination helpers that will be added to
atoms/api/pagination.py (BE-130):
- apply_to_query() - Apply pagination params to SQLAlchemy query
- create_paginated_response() - Create standardized paginated response

These tests verify the enhanced pagination functionality beyond the existing
basic pagination helpers.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest
from sqlalchemy import select

from pattern_stack.atoms.api.pagination import PaginationParams

# Note: These imports will fail until BE-130 is implemented
# This is expected for TDD approach - tests define the interface
try:
    from pattern_stack.atoms.api.pagination import (
        apply_to_query,
        create_paginated_response,
    )

    ENHANCED_PAGINATION_AVAILABLE = True
except ImportError:
    ENHANCED_PAGINATION_AVAILABLE = False

pytestmark = pytest.mark.skipif(
    not ENHANCED_PAGINATION_AVAILABLE,
    reason="Enhanced pagination not yet implemented (BE-130)",
)


@pytest.mark.unit
class TestApplyToQuery:
    """Test apply_to_query() helper function."""

    def test_apply_to_query_returns_query(self):
        """apply_to_query returns a query object."""
        # Create mock query
        query = MagicMock()
        query.offset.return_value = query
        query.limit.return_value = query

        params = PaginationParams(page=1, size=10)
        result = apply_to_query(query, params)

        assert result is not None

    def test_apply_to_query_calls_offset(self):
        """apply_to_query applies offset to query."""
        query = MagicMock()
        query.offset.return_value = query
        query.limit.return_value = query

        params = PaginationParams(page=2, size=10)
        apply_to_query(query, params)

        # Should call offset with (page-1) * size = 1 * 10 = 10
        query.offset.assert_called_once_with(10)

    def test_apply_to_query_calls_limit(self):
        """apply_to_query applies limit to query."""
        query = MagicMock()
        query.offset.return_value = query
        query.limit.return_value = query

        params = PaginationParams(page=1, size=25)
        apply_to_query(query, params)

        query.limit.assert_called_once_with(25)

    def test_apply_to_query_with_page_1(self):
        """apply_to_query with page 1 has offset 0."""
        query = MagicMock()
        query.offset.return_value = query
        query.limit.return_value = query

        params = PaginationParams(page=1, size=20)
        apply_to_query(query, params)

        query.offset.assert_called_once_with(0)

    def test_apply_to_query_with_page_3(self):
        """apply_to_query with page 3 calculates correct offset."""
        query = MagicMock()
        query.offset.return_value = query
        query.limit.return_value = query

        params = PaginationParams(page=3, size=15)
        apply_to_query(query, params)

        # Offset should be (3-1) * 15 = 30
        query.offset.assert_called_once_with(30)

    def test_apply_to_query_preserves_query_filters(self):
        """apply_to_query does not modify existing query filters."""
        # This is a behavioral test - offset/limit should be additive
        query = MagicMock()
        query.offset.return_value = query
        query.limit.return_value = query

        params = PaginationParams(page=1, size=10)
        apply_to_query(query, params)

        # Query methods should be called, not replaced
        assert query.offset.called
        assert query.limit.called

    def test_apply_to_query_with_select_statement(self):
        """apply_to_query works with SQLAlchemy Select statements."""
        # Create a real Select statement
        from pattern_stack.atoms.patterns import BasePattern

        stmt = select(BasePattern)
        params = PaginationParams(page=2, size=20)

        result = apply_to_query(stmt, params)

        # Result should have offset and limit applied
        # Check that result is a Select statement
        assert result is not None
        # In SQLAlchemy 2.0, we can check _offset_clause and _limit_clause
        if hasattr(result, "_offset_clause"):
            assert result._offset_clause is not None
        if hasattr(result, "_limit_clause"):
            assert result._limit_clause is not None


@pytest.mark.unit
class TestCreatePaginatedResponse:
    """Test create_paginated_response() helper function."""

    def test_create_paginated_response_structure(self):
        """create_paginated_response returns dict with items and meta."""
        items = [{"id": 1}, {"id": 2}, {"id": 3}]
        params = PaginationParams(page=1, size=10)
        total_items = 3

        response = create_paginated_response(items, params, total_items)

        assert isinstance(response, dict)
        assert "items" in response
        assert "meta" in response

    def test_create_paginated_response_items(self):
        """create_paginated_response includes all items."""
        items = [{"id": i} for i in range(5)]
        params = PaginationParams(page=1, size=10)
        total_items = 5

        response = create_paginated_response(items, params, total_items)

        assert len(response["items"]) == 5
        assert response["items"] == items

    def test_create_paginated_response_meta_structure(self):
        """create_paginated_response meta has required fields."""
        items = [{"id": 1}]
        params = PaginationParams(page=1, size=10)
        total_items = 1

        response = create_paginated_response(items, params, total_items)

        meta = response["meta"]
        assert "current_page" in meta
        assert "per_page" in meta
        assert "total_items" in meta
        assert "total_pages" in meta

    def test_create_paginated_response_meta_values(self):
        """create_paginated_response meta has correct values."""
        items = [{"id": i} for i in range(10)]
        params = PaginationParams(page=2, size=10)
        total_items = 25

        response = create_paginated_response(items, params, total_items)

        meta = response["meta"]
        assert meta["current_page"] == 2
        assert meta["per_page"] == 10
        assert meta["total_items"] == 25
        assert meta["total_pages"] == 3  # ceil(25/10)

    def test_create_paginated_response_empty_items(self):
        """create_paginated_response handles empty item list."""
        items: list[Any] = []
        params = PaginationParams(page=1, size=10)
        total_items = 0

        response = create_paginated_response(items, params, total_items)

        assert response["items"] == []
        assert response["meta"]["total_items"] == 0
        assert response["meta"]["total_pages"] == 0

    def test_create_paginated_response_single_page(self):
        """create_paginated_response for single page dataset."""
        items = [{"id": i} for i in range(8)]
        params = PaginationParams(page=1, size=10)
        total_items = 8

        response = create_paginated_response(items, params, total_items)

        meta = response["meta"]
        assert meta["current_page"] == 1
        assert meta["total_pages"] == 1

    def test_create_paginated_response_last_page(self):
        """create_paginated_response for last page with partial items."""
        items = [{"id": i} for i in range(5)]  # Only 5 items on last page
        params = PaginationParams(page=3, size=10)
        total_items = 25

        response = create_paginated_response(items, params, total_items)

        assert len(response["items"]) == 5
        assert response["meta"]["current_page"] == 3
        assert response["meta"]["total_pages"] == 3

    def test_create_paginated_response_includes_links(self):
        """create_paginated_response may include navigation links."""
        items = [{"id": i} for i in range(10)]
        params = PaginationParams(page=2, size=10)
        total_items = 30

        response = create_paginated_response(items, params, total_items)

        # Links might be in meta or at top level
        # This is flexible - implementation can choose
        assert "meta" in response
        # Links are optional but if present should be useful

    def test_create_paginated_response_type_preservation(self):
        """create_paginated_response preserves item types."""
        # Test with different item types
        dict_items = [{"id": 1}, {"id": 2}]
        params = PaginationParams(page=1, size=10)

        response = create_paginated_response(dict_items, params, 2)
        assert all(isinstance(item, dict) for item in response["items"])

    def test_create_paginated_response_large_dataset(self):
        """create_paginated_response handles large datasets efficiently."""
        # Simulate large dataset
        items = [{"id": i} for i in range(100)]
        params = PaginationParams(page=1, size=100)
        total_items = 10000

        response = create_paginated_response(items, params, total_items)

        assert len(response["items"]) == 100
        assert response["meta"]["total_items"] == 10000
        assert response["meta"]["total_pages"] == 100


@pytest.mark.unit
class TestPaginationEnhancementsIntegration:
    """Test integration between enhanced pagination helpers."""

    def test_apply_and_create_workflow(self):
        """Test typical workflow: apply_to_query then create_paginated_response."""
        # This tests the common pattern:
        # 1. Apply pagination to query
        # 2. Execute query to get items
        # 3. Create response with items and pagination metadata

        # Mock query
        query = MagicMock()
        query.offset.return_value = query
        query.limit.return_value = query

        params = PaginationParams(page=1, size=10)

        # Step 1: Apply pagination
        paginated_query = apply_to_query(query, params)
        assert paginated_query is not None

        # Step 2: Simulate getting items (would be from db)
        items = [{"id": i} for i in range(10)]

        # Step 3: Create response
        response = create_paginated_response(items, params, total_items=25)

        assert response["items"] == items
        assert response["meta"]["current_page"] == 1
        assert response["meta"]["total_pages"] == 3

    def test_backward_compatibility_with_existing_pagination(self):
        """Enhanced helpers work alongside existing pagination utilities."""
        from pattern_stack.atoms.api.pagination import (
            PaginationMeta,
            PaginationResult,
        )

        # Existing pagination still works
        params = PaginationParams(page=1, size=10)
        meta = PaginationMeta(
            current_page=1, per_page=10, total_items=25, total_pages=3
        )
        result = PaginationResult(items=[{"id": 1}], meta=meta)

        assert result.items == [{"id": 1}]
        assert result.meta.total_pages == 3

        # New helpers should coexist
        response = create_paginated_response([{"id": 1}], params, 25)
        assert response["items"] == [{"id": 1}]
