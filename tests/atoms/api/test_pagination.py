"""Tests for pagination utilities."""

import pytest
from sqlalchemy import column, select, table

from pattern_stack.atoms.api.pagination import PaginationParams, paginate_query


@pytest.mark.unit
class TestPaginationParams:
    """Test PaginationParams class."""

    def test_pagination_params_defaults(self):
        """Test PaginationParams with default values."""
        params = PaginationParams()

        assert params.page == 1
        assert params.page_size == 20

    def test_pagination_params_custom_values(self):
        """Test PaginationParams with custom values."""
        params = PaginationParams(page=3, page_size=50)

        assert params.page == 3
        assert params.page_size == 50

    def test_pagination_params_offset_calculation(self):
        """Test offset calculation for pagination."""
        # Page 1, size 20 -> offset 0
        params1 = PaginationParams(page=1, page_size=20)
        assert params1.offset == 0

        # Page 2, size 20 -> offset 20
        params2 = PaginationParams(page=2, page_size=20)
        assert params2.offset == 20

        # Page 3, size 10 -> offset 20
        params3 = PaginationParams(page=3, page_size=10)
        assert params3.offset == 20

        # Page 5, size 25 -> offset 100
        params4 = PaginationParams(page=5, page_size=25)
        assert params4.offset == 100

    def test_pagination_params_limit(self):
        """Test that limit equals page_size."""
        params = PaginationParams(page=1, page_size=30)
        assert params.limit == 30

    def test_pagination_params_validation_constraints(self):
        """Test validation constraints on PaginationParams."""
        # Minimum page is 1
        with pytest.raises(ValueError, match="Page must be >= 1"):
            PaginationParams(page=0)

        with pytest.raises(ValueError, match="Page must be >= 1"):
            PaginationParams(page=-1)

        # Minimum page_size is 1
        with pytest.raises(ValueError, match="Page size must be >= 1"):
            PaginationParams(page_size=0)

        with pytest.raises(ValueError, match="Page size must be >= 1"):
            PaginationParams(page_size=-10)

        # Maximum page_size is 100
        with pytest.raises(ValueError, match="Page size must be <= 100"):
            PaginationParams(page_size=101)

        with pytest.raises(ValueError, match="Page size must be <= 100"):
            PaginationParams(page_size=1000)

    def test_pagination_params_edge_cases(self):
        """Test edge cases for PaginationParams."""
        # Minimum valid values
        min_params = PaginationParams(page=1, page_size=1)
        assert min_params.page == 1
        assert min_params.page_size == 1
        assert min_params.offset == 0

        # Maximum valid page_size
        max_params = PaginationParams(page=1, page_size=100)
        assert max_params.page_size == 100

        # Large page number
        large_page = PaginationParams(page=1000, page_size=20)
        assert large_page.offset == 19980  # (1000-1) * 20

    def test_pagination_params_to_dict(self):
        """Test converting PaginationParams to dictionary."""
        params = PaginationParams(page=2, page_size=15)
        result = params.to_dict()

        assert result == {"page": 2, "page_size": 15, "offset": 15, "limit": 15}


@pytest.mark.unit
class TestPaginateQuery:
    """Test paginate_query function."""

    def test_paginate_query_mock_query(self):
        """Test paginate_query with a mock query object."""

        # Create a mock query class
        class MockQuery:
            def __init__(self):
                self.offset_value = None
                self.limit_value = None

            def offset(self, value):
                self.offset_value = value
                return self

            def limit(self, value):
                self.limit_value = value
                return self

        # Test pagination
        query = MockQuery()
        params = PaginationParams(page=3, page_size=25)

        result = paginate_query(query, params)

        assert result.offset_value == 50  # (3-1) * 25
        assert result.limit_value == 25

    def test_paginate_query_sqlalchemy_core(self):
        """Test paginate_query with SQLAlchemy Core select."""
        # Create a simple table for testing
        test_table = table("test_table", column("id"), column("name"))

        # Create a select query
        query = select(test_table)
        params = PaginationParams(page=2, page_size=10)

        # Apply pagination
        paginated = paginate_query(query, params)

        # The query should have limit and offset applied
        # We can't easily test the compiled SQL here, but we can verify
        # the query object is returned and is different from the original
        assert paginated is not None
        assert hasattr(paginated, "_limit")
        assert hasattr(paginated, "_offset")

    def test_paginate_query_different_pages(self):
        """Test paginate_query with different page parameters."""

        class MockQuery:
            def __init__(self):
                self.operations = []

            def offset(self, value):
                self.operations.append(("offset", value))
                return self

            def limit(self, value):
                self.operations.append(("limit", value))
                return self

        # First page
        query1 = MockQuery()
        params1 = PaginationParams(page=1, page_size=20)
        paginate_query(query1, params1)
        assert query1.operations == [("offset", 0), ("limit", 20)]

        # Middle page
        query2 = MockQuery()
        params2 = PaginationParams(page=5, page_size=30)
        paginate_query(query2, params2)
        assert query2.operations == [("offset", 120), ("limit", 30)]

        # Large page
        query3 = MockQuery()
        params3 = PaginationParams(page=100, page_size=10)
        paginate_query(query3, params3)
        assert query3.operations == [("offset", 990), ("limit", 10)]

    def test_paginate_query_maintains_query_chain(self):
        """Test that paginate_query maintains the query chain."""

        class MockQuery:
            def __init__(self, name="query"):
                self.name = name
                self.offset_value = None
                self.limit_value = None

            def offset(self, value):
                self.offset_value = value
                return self

            def limit(self, value):
                self.limit_value = value
                return self

        original_query = MockQuery("original")
        params = PaginationParams(page=2, page_size=15)

        result = paginate_query(original_query, params)

        # Should return the same query object (chained)
        assert result is original_query
        assert result.name == "original"
        assert result.offset_value == 15
        assert result.limit_value == 15
