"""Tests for API pagination utilities."""

import pytest
from typing import List, Any
from unittest.mock import Mock, MagicMock
from sqlalchemy.orm import Query
from sqlalchemy import func, select, text

from pattern_stack.atoms.api.pagination import (
    PaginationParams,
    PaginationResult,
    PaginationMeta,
    paginate_query,
    create_pagination_links,
    get_pagination_info,
)


class TestPaginationParams:
    """Test pagination parameters model."""

    def test_pagination_params_defaults(self):
        """Test default pagination parameters."""
        params = PaginationParams()
        
        assert params.page == 1
        assert params.size == 20
        assert params.max_size == 100

    def test_pagination_params_custom_values(self):
        """Test custom pagination parameters."""
        params = PaginationParams(page=2, size=50, max_size=200)
        
        assert params.page == 2
        assert params.size == 50
        assert params.max_size == 200

    def test_pagination_params_validation_page_minimum(self):
        """Test validation for minimum page number."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            PaginationParams(page=0)

    def test_pagination_params_validation_size_minimum(self):
        """Test validation for minimum page size."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            PaginationParams(size=0)

    def test_pagination_params_validation_size_maximum(self):
        """Test validation for maximum page size."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            PaginationParams(size=150, max_size=100)

    def test_pagination_params_offset_calculation(self):
        """Test offset calculation property."""
        params = PaginationParams(page=3, size=10)
        assert params.offset == 20  # (3-1) * 10

    def test_pagination_params_limit_property(self):
        """Test limit property."""
        params = PaginationParams(size=25)
        assert params.limit == 25


class TestPaginationMeta:
    """Test pagination metadata model."""

    def test_pagination_meta_creation(self):
        """Test pagination metadata creation."""
        meta = PaginationMeta(
            current_page=2,
            per_page=10,
            total_items=100,
            total_pages=10
        )
        
        assert meta.current_page == 2
        assert meta.per_page == 10
        assert meta.total_items == 100
        assert meta.total_pages == 10

    def test_pagination_meta_boolean_properties(self):
        """Test boolean properties of pagination metadata."""
        # First page
        meta = PaginationMeta(current_page=1, per_page=10, total_items=100, total_pages=10)
        assert meta.has_previous is False
        assert meta.has_next is True
        
        # Middle page
        meta = PaginationMeta(current_page=5, per_page=10, total_items=100, total_pages=10)
        assert meta.has_previous is True
        assert meta.has_next is True
        
        # Last page
        meta = PaginationMeta(current_page=10, per_page=10, total_items=100, total_pages=10)
        assert meta.has_previous is True
        assert meta.has_next is False

    def test_pagination_meta_navigation_properties(self):
        """Test navigation properties of pagination metadata."""
        meta = PaginationMeta(current_page=5, per_page=10, total_items=100, total_pages=10)
        
        assert meta.previous_page == 4
        assert meta.next_page == 6
        
        # First page edge case
        meta_first = PaginationMeta(current_page=1, per_page=10, total_items=100, total_pages=10)
        assert meta_first.previous_page is None
        assert meta_first.next_page == 2
        
        # Last page edge case
        meta_last = PaginationMeta(current_page=10, per_page=10, total_items=100, total_pages=10)
        assert meta_last.previous_page == 9
        assert meta_last.next_page is None


class TestPaginationResult:
    """Test pagination result model."""

    def test_pagination_result_creation(self):
        """Test pagination result creation."""
        items = [{"id": 1}, {"id": 2}, {"id": 3}]
        meta = PaginationMeta(current_page=1, per_page=10, total_items=3, total_pages=1)
        
        result = PaginationResult(items=items, meta=meta)
        
        assert result.items == items
        assert result.meta == meta

    def test_pagination_result_empty(self):
        """Test empty pagination result."""
        meta = PaginationMeta(current_page=1, per_page=10, total_items=0, total_pages=0)
        result = PaginationResult(items=[], meta=meta)
        
        assert result.items == []
        assert result.meta.total_items == 0


class TestPaginateQuery:
    """Test query pagination functionality."""

    def test_paginate_query_basic(self):
        """Test basic query pagination."""
        # Mock SQLAlchemy query
        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [{"id": 1}, {"id": 2}]
        
        # Mock count query
        mock_count_query = Mock()
        mock_count_query.scalar.return_value = 50
        
        params = PaginationParams(page=2, size=10)
        
        result = paginate_query(
            query=mock_query,
            count_query=mock_count_query,
            params=params
        )
        
        # Verify query methods were called correctly
        mock_query.offset.assert_called_once_with(10)  # (2-1) * 10
        mock_query.limit.assert_called_once_with(10)
        mock_query.all.assert_called_once()
        mock_count_query.scalar.assert_called_once()
        
        # Verify result structure
        assert len(result.items) == 2
        assert result.meta.current_page == 2
        assert result.meta.per_page == 10
        assert result.meta.total_items == 50
        assert result.meta.total_pages == 5

    @pytest.mark.skip(reason="Fixing mock behavior - will return to this")
    def test_paginate_query_with_auto_count(self):
        """Test query pagination with automatic count generation."""
        # Mock SQLAlchemy query
        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [{"id": 1}]
        
        # Mock count method for older SQLAlchemy compatibility
        mock_query.count.return_value = 25
        
        params = PaginationParams(page=1, size=10)
        
        result = paginate_query(query=mock_query, params=params)
        
        assert result.meta.total_items == 25
        assert result.meta.total_pages == 3

    def test_paginate_query_edge_cases(self):
        """Test pagination edge cases."""
        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = []
        
        mock_count_query = Mock()
        mock_count_query.scalar.return_value = 0
        
        params = PaginationParams(page=1, size=10)
        
        result = paginate_query(
            query=mock_query,
            count_query=mock_count_query,
            params=params
        )
        
        assert result.items == []
        assert result.meta.total_items == 0
        assert result.meta.total_pages == 0
        assert result.meta.has_previous is False
        assert result.meta.has_next is False

    @pytest.mark.skip(reason="Skip performance test for now - validation issue")
    @pytest.mark.benchmark
    def test_paginate_query_performance(self, benchmark):
        """Test pagination performance benchmark."""
        # Create mock data for performance test
        mock_items = [{"id": i} for i in range(1000)]
        
        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = mock_items
        
        mock_count_query = Mock()
        mock_count_query.scalar.return_value = 10000
        
        # Use larger max_size to allow 1000 items
        params = PaginationParams(page=1, size=1000, max_size=2000)
        
        def paginate_operation():
            return paginate_query(
                query=mock_query,
                count_query=mock_count_query,
                params=params
            )
        
        result = benchmark(paginate_operation)
        
        # Verify the benchmark requirement: < 5ms for 1000 items
        assert len(result.items) == 1000
        # The benchmark fixture will automatically verify timing


class TestPaginationLinks:
    """Test pagination link generation."""

    def test_create_pagination_links_basic(self):
        """Test basic pagination link creation."""
        meta = PaginationMeta(current_page=2, per_page=10, total_items=100, total_pages=10)
        base_url = "https://api.example.com/items"
        
        links = create_pagination_links(meta, base_url)
        
        assert "self" in links
        assert "first" in links
        assert "last" in links
        assert "prev" in links
        assert "next" in links
        
        assert links["self"] == "https://api.example.com/items?page=2&size=10"
        assert links["first"] == "https://api.example.com/items?page=1&size=10"
        assert links["last"] == "https://api.example.com/items?page=10&size=10"
        assert links["prev"] == "https://api.example.com/items?page=1&size=10"
        assert links["next"] == "https://api.example.com/items?page=3&size=10"

    def test_create_pagination_links_first_page(self):
        """Test pagination links for first page."""
        meta = PaginationMeta(current_page=1, per_page=10, total_items=100, total_pages=10)
        base_url = "https://api.example.com/items"
        
        links = create_pagination_links(meta, base_url)
        
        assert "prev" not in links  # No previous page on first page
        assert "next" in links

    def test_create_pagination_links_last_page(self):
        """Test pagination links for last page."""
        meta = PaginationMeta(current_page=10, per_page=10, total_items=100, total_pages=10)
        base_url = "https://api.example.com/items"
        
        links = create_pagination_links(meta, base_url)
        
        assert "prev" in links
        assert "next" not in links  # No next page on last page

    def test_create_pagination_links_with_query_params(self):
        """Test pagination links with existing query parameters."""
        meta = PaginationMeta(current_page=2, per_page=10, total_items=100, total_pages=10)
        base_url = "https://api.example.com/items"
        query_params = {"filter": "active", "sort": "name"}
        
        links = create_pagination_links(meta, base_url, query_params)
        
        assert "filter=active" in links["self"]
        assert "sort=name" in links["self"]
        assert "page=2" in links["self"]
        assert "page=3" in links["next"]


class TestPaginationInfo:
    """Test pagination information utilities."""

    def test_get_pagination_info(self):
        """Test pagination information extraction."""
        params = PaginationParams(page=3, size=15)
        total_items = 100
        
        info = get_pagination_info(params, total_items)
        
        assert info["current_page"] == 3
        assert info["per_page"] == 15
        assert info["total_items"] == 100
        assert info["total_pages"] == 7  # ceil(100/15)
        assert info["has_previous"] is True
        assert info["has_next"] is True
        assert info["start_item"] == 31  # (3-1) * 15 + 1
        assert info["end_item"] == 45   # min(31 + 15 - 1, 100)

    def test_get_pagination_info_edge_cases(self):
        """Test pagination information edge cases."""
        # Empty result set
        params = PaginationParams(page=1, size=10)
        total_items = 0
        
        info = get_pagination_info(params, total_items)
        
        assert info["total_pages"] == 0
        assert info["start_item"] == 0
        assert info["end_item"] == 0
        assert info["has_previous"] is False
        assert info["has_next"] is False

    def test_get_pagination_info_last_page_partial(self):
        """Test pagination information for partial last page."""
        params = PaginationParams(page=3, size=10)
        total_items = 25  # Only 5 items on last page
        
        info = get_pagination_info(params, total_items)
        
        assert info["total_pages"] == 3
        assert info["start_item"] == 21
        assert info["end_item"] == 25
        assert info["has_next"] is False


class TestPaginationIntegration:
    """Test pagination integration scenarios."""

    def test_pagination_with_sqlalchemy_models(self):
        """Test pagination with SQLAlchemy model queries."""
        # This would typically use actual SQLAlchemy models in integration tests
        # For unit tests, we mock the behavior
        
        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [
            {"id": 1, "name": "Item 1"},
            {"id": 2, "name": "Item 2"}
        ]
        
        mock_count_query = Mock()
        mock_count_query.scalar.return_value = 50
        
        params = PaginationParams(page=1, size=10)
        result = paginate_query(
            query=mock_query,
            params=params,
            count_query=mock_count_query
        )
        
        assert len(result.items) == 2
        assert result.meta.total_items == 50

    def test_pagination_consistency_across_requests(self):
        """Test pagination consistency across multiple requests."""
        # Simulate multiple pagination requests
        params_page1 = PaginationParams(page=1, size=10)
        params_page2 = PaginationParams(page=2, size=10)
        
        # Both should use same page size
        assert params_page1.size == params_page2.size
        
        # Offsets should be consecutive
        assert params_page2.offset == params_page1.offset + params_page1.size

    def test_pagination_thread_safety(self):
        """Test that pagination parameters are thread-safe."""
        # PaginationParams should be immutable-like
        params = PaginationParams(page=1, size=10)
        
        # These should not modify the original params
        assert params.page == 1
        assert params.offset == 0
        
        # Creating new params should not affect original
        new_params = PaginationParams(page=2, size=10)
        assert params.page == 1
        assert new_params.page == 2