"""Extended tests for API pagination utilities to improve coverage."""

from unittest.mock import Mock, patch

import pytest

from pattern_stack.atoms.api.pagination import (
    PaginationHelper,
    PaginationParams,
    _create_count_statement,
    _get_total_count,
    calculate_pagination_window,
    extract_pagination_params,
    paginate_query,
)


class TestPaginateQueryExtended:
    """Extended tests for paginate_query function."""

    def test_paginate_query_count_query_with_count_method(self) -> None:
        """Test paginate_query when count_query has count() method."""
        # Mock main query
        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [{"id": 1}, {"id": 2}]

        # Mock count_query with count() method (no scalar method)
        mock_count_query = Mock()
        mock_count_query.count.return_value = 75
        # Ensure scalar doesn't exist
        del mock_count_query.scalar

        params = PaginationParams(page=1, size=10)

        result = paginate_query(
            query=mock_query, params=params, count_query=mock_count_query
        )

        # Verify count() was called
        mock_count_query.count.assert_called_once()

        assert result.meta.total_items == 75
        assert result.meta.total_pages == 8

    def test_paginate_query_count_query_fallback(self) -> None:
        """Test paginate_query when count_query has neither scalar nor count."""
        # Mock main query
        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = []

        # Mock count_query with neither scalar nor count
        mock_count_query = Mock(spec=[])  # No methods

        params = PaginationParams(page=1, size=10)

        result = paginate_query(
            query=mock_query, params=params, count_query=mock_count_query
        )

        # Should default to 0
        assert result.meta.total_items == 0
        assert result.meta.total_pages == 0

    def test_paginate_query_with_select_statement(self) -> None:
        """Test paginate_query with SQLAlchemy Select statement."""
        # Mock a Select statement with session
        mock_session = Mock()
        mock_execute_result = Mock()
        mock_scalars_result = Mock()
        mock_scalars_result.__iter__ = Mock(return_value=iter([{"id": 1}, {"id": 2}]))
        mock_execute_result.scalars.return_value = mock_scalars_result
        mock_session.execute.return_value = mock_execute_result

        mock_query = Mock()
        mock_query.session = mock_session
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        # No 'all' method for Select statements
        del mock_query.all

        # Mock count
        with patch(
            "pattern_stack.atoms.api.pagination._get_total_count", return_value=100
        ):
            params = PaginationParams(page=2, size=10)
            result = paginate_query(query=mock_query, params=params)

            # Verify offset and limit were applied
            mock_query.offset.assert_called_once_with(10)
            mock_query.limit.assert_called_once_with(10)

            # Verify session.execute was called
            mock_session.execute.assert_called_once()

            assert len(result.items) == 2
            assert result.meta.total_items == 100

    def test_paginate_query_fallback_empty_items(self) -> None:
        """Test paginate_query when query has no recognized methods."""
        # Mock query with no recognized methods
        mock_query = Mock(spec=[])

        params = PaginationParams(page=1, size=10)

        with patch(
            "pattern_stack.atoms.api.pagination._get_total_count", return_value=0
        ):
            result = paginate_query(query=mock_query, params=params)

            assert result.items == []
            assert result.meta.total_items == 0


class TestGetTotalCount:
    """Test _get_total_count function."""

    def test_get_total_count_with_statement_and_session(self) -> None:
        """Test _get_total_count with SQLAlchemy 2.0+ query."""
        mock_query = Mock()
        mock_query.statement = Mock()
        mock_query.session = Mock()

        # Mock successful count
        mock_query.session.execute.return_value.scalar.return_value = 42

        with patch(
            "pattern_stack.atoms.api.pagination._create_count_statement",
            return_value=Mock(),
        ):
            count = _get_total_count(mock_query)
            assert count == 42

    def test_get_total_count_with_count_method(self) -> None:
        """Test _get_total_count fallback to count() method."""
        mock_query = Mock()
        mock_query.count.return_value = 25
        # No statement or session attributes
        del mock_query.statement
        del mock_query.session

        count = _get_total_count(mock_query)
        assert count == 25

    def test_get_total_count_attribute_error(self) -> None:
        """Test _get_total_count handles AttributeError."""
        mock_query = Mock()
        mock_query.statement = Mock()
        mock_query.session = Mock()
        # Make session.execute raise AttributeError
        mock_query.session.execute.side_effect = AttributeError("No execute")

        count = _get_total_count(mock_query)
        assert count == 0

    def test_get_total_count_type_error(self) -> None:
        """Test _get_total_count handles TypeError."""
        mock_query = Mock()
        mock_query.count.side_effect = TypeError("Cannot count")

        count = _get_total_count(mock_query)
        assert count == 0

    def test_get_total_count_value_error(self) -> None:
        """Test _get_total_count handles ValueError."""
        mock_query = Mock()
        # Return a non-integer value that would cause issues if not handled properly
        mock_query.count.return_value = "not_a_number"

        count = _get_total_count(mock_query)
        assert count == 0

    def test_get_total_count_generic_exception(self) -> None:
        """Test _get_total_count handles generic exceptions."""
        mock_query = Mock()
        mock_query.statement = Mock()
        mock_query.session = Mock()
        mock_query.session.execute.side_effect = Exception("Database error")

        # Should also not have count method
        del mock_query.count

        count = _get_total_count(mock_query)
        assert count == 0

    def test_get_total_count_none_scalar_result(self) -> None:
        """Test _get_total_count when scalar returns None."""
        mock_query = Mock()
        mock_query.statement = Mock()
        mock_query.session = Mock()
        mock_query.session.execute.return_value.scalar.return_value = None

        with patch(
            "pattern_stack.atoms.api.pagination._create_count_statement",
            return_value=Mock(),
        ):
            count = _get_total_count(mock_query)
            assert count == 0

    def test_get_total_count_create_statement_returns_none(self) -> None:
        """Test _get_total_count when _create_count_statement returns None."""
        mock_query = Mock()
        mock_query.statement = Mock()
        mock_query.session = Mock()
        # Remove count method to test fallback path
        del mock_query.count

        with patch(
            "pattern_stack.atoms.api.pagination._create_count_statement",
            return_value=None,
        ):
            count = _get_total_count(mock_query)
            assert count == 0


class TestCreateCountStatement:
    """Test _create_count_statement function."""

    def test_create_count_statement_with_alias(self) -> None:
        """Test _create_count_statement with statement that has alias."""
        mock_stmt = Mock()
        mock_alias = Mock()
        mock_stmt.alias.return_value = mock_alias

        # Patch select to avoid SQLAlchemy validation
        with patch("pattern_stack.atoms.api.pagination.select") as mock_select:
            mock_select_obj = Mock()
            mock_select.return_value = mock_select_obj

            result = _create_count_statement(mock_stmt)

            # Should create select(func.count()).select_from(alias)
            assert result is not None
            mock_stmt.alias.assert_called_once()
            mock_select_obj.select_from.assert_called_once()

    def test_create_count_statement_with_subquery(self) -> None:
        """Test _create_count_statement fallback to subquery."""
        mock_stmt = Mock()
        # No alias method
        del mock_stmt.alias
        mock_subquery = Mock()
        mock_stmt.subquery.return_value = mock_subquery

        # Patch select to avoid SQLAlchemy validation
        with patch("pattern_stack.atoms.api.pagination.select") as mock_select:
            mock_select_obj = Mock()
            mock_select.return_value = mock_select_obj

            result = _create_count_statement(mock_stmt)

            assert result is not None
            mock_stmt.subquery.assert_called_once()
            mock_select_obj.select_from.assert_called_once()

    def test_create_count_statement_direct_select_from(self) -> None:
        """Test _create_count_statement last resort with direct select_from."""
        mock_stmt = Mock()
        # No alias or subquery methods
        del mock_stmt.alias
        del mock_stmt.subquery

        # Patch select to avoid SQLAlchemy validation
        with patch("pattern_stack.atoms.api.pagination.select") as mock_select:
            mock_select_obj = Mock()
            mock_select.return_value = mock_select_obj

            result = _create_count_statement(mock_stmt)

            # Should still return a select statement
            assert result is not None
            mock_select_obj.select_from.assert_called_once_with(mock_stmt)

    def test_create_count_statement_attribute_error(self) -> None:
        """Test _create_count_statement handles AttributeError."""
        mock_stmt = Mock()
        mock_stmt.alias.side_effect = AttributeError("No alias")

        result = _create_count_statement(mock_stmt)
        assert result is None

    def test_create_count_statement_type_error(self) -> None:
        """Test _create_count_statement handles TypeError."""
        mock_stmt = Mock()
        mock_stmt.alias.side_effect = TypeError("Wrong type")

        result = _create_count_statement(mock_stmt)
        assert result is None

    def test_create_count_statement_value_error(self) -> None:
        """Test _create_count_statement handles ValueError."""
        mock_stmt = Mock()
        mock_stmt.alias.side_effect = ValueError("Invalid value")

        result = _create_count_statement(mock_stmt)
        assert result is None


class TestPaginationHelper:
    """Test PaginationHelper class."""

    def test_pagination_helper_init(self) -> None:
        """Test PaginationHelper initialization."""
        helper = PaginationHelper()
        assert helper.default_size == 20
        assert helper.max_size == 100

        # Test with custom values
        helper_custom = PaginationHelper(default_size=50, max_size=200)
        assert helper_custom.default_size == 50
        assert helper_custom.max_size == 200

    def test_pagination_helper_create_params_default(self) -> None:
        """Test PaginationHelper.create_params with default size."""
        helper = PaginationHelper(default_size=30, max_size=150)

        # No size provided, should use default
        params = helper.create_params(page=2)

        assert params.page == 2
        assert params.size == 30
        assert params.max_size == 150

    def test_pagination_helper_create_params_custom(self) -> None:
        """Test PaginationHelper.create_params with custom size."""
        helper = PaginationHelper(default_size=20, max_size=100)

        params = helper.create_params(page=3, size=25)

        assert params.page == 3
        assert params.size == 25
        assert params.max_size == 100

    def test_pagination_helper_paginate(self) -> None:
        """Test PaginationHelper.paginate method."""
        helper = PaginationHelper(default_size=15, max_size=100)

        # Mock query
        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [{"id": 1}]

        # Mock count
        mock_count_query = Mock()
        mock_count_query.scalar.return_value = 50

        result = helper.paginate(
            query=mock_query, page=2, size=10, count_query=mock_count_query
        )

        assert result.meta.current_page == 2
        assert result.meta.per_page == 10
        assert result.meta.total_items == 50

    def test_pagination_helper_paginate_default_size(self) -> None:
        """Test PaginationHelper.paginate with default size."""
        helper = PaginationHelper(default_size=25)

        mock_query = Mock()
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = []

        with patch(
            "pattern_stack.atoms.api.pagination._get_total_count", return_value=100
        ):
            result = helper.paginate(query=mock_query, page=1)

            assert result.meta.per_page == 25  # Uses default


class TestExtractPaginationParams:
    """Test extract_pagination_params function."""

    def test_extract_pagination_params_defaults(self) -> None:
        """Test extract_pagination_params with default values."""
        params = extract_pagination_params()

        assert params.page == 1
        assert params.size == 20
        assert params.max_size == 100

    def test_extract_pagination_params_custom(self) -> None:
        """Test extract_pagination_params with custom values."""
        params = extract_pagination_params(page=5, size=30, max_size=200)

        assert params.page == 5
        assert params.size == 30
        assert params.max_size == 200

    def test_extract_pagination_params_validation(self) -> None:
        """Test extract_pagination_params validates inputs."""
        from pydantic import ValidationError

        # Invalid page
        with pytest.raises(ValidationError):
            extract_pagination_params(page=0)

        # Invalid size
        with pytest.raises(ValidationError):
            extract_pagination_params(size=0)

        # Size exceeds max_size
        with pytest.raises(ValidationError):
            extract_pagination_params(size=150, max_size=100)


class TestCalculatePaginationWindow:
    """Test calculate_pagination_window function."""

    def test_calculate_pagination_window_middle(self) -> None:
        """Test pagination window in the middle of pages."""
        result = calculate_pagination_window(
            current_page=5, total_pages=10, window_size=5
        )

        assert result["start_page"] == 3
        assert result["end_page"] == 7
        assert result["pages"] == [3, 4, 5, 6, 7]
        assert result["show_first"] is True
        assert result["show_last"] is True
        assert result["show_prev_ellipsis"] is True
        assert result["show_next_ellipsis"] is True

    def test_calculate_pagination_window_near_start(self) -> None:
        """Test pagination window near the start."""
        result = calculate_pagination_window(
            current_page=2, total_pages=10, window_size=5
        )

        # Should adjust to show full window from start
        assert result["start_page"] == 1
        assert result["end_page"] == 5
        assert result["pages"] == [1, 2, 3, 4, 5]
        assert result["show_first"] is False
        assert result["show_last"] is True
        assert result["show_prev_ellipsis"] is False
        assert result["show_next_ellipsis"] is True

    def test_calculate_pagination_window_near_end(self) -> None:
        """Test pagination window near the end."""
        result = calculate_pagination_window(
            current_page=9, total_pages=10, window_size=5
        )

        # Should adjust to show full window to end
        assert result["start_page"] == 6
        assert result["end_page"] == 10
        assert result["pages"] == [6, 7, 8, 9, 10]
        assert result["show_first"] is True
        assert result["show_last"] is False
        assert result["show_prev_ellipsis"] is True
        assert result["show_next_ellipsis"] is False

    def test_calculate_pagination_window_small_total(self) -> None:
        """Test pagination window when total pages < window size."""
        result = calculate_pagination_window(
            current_page=2, total_pages=3, window_size=5
        )

        assert result["start_page"] == 1
        assert result["end_page"] == 3
        assert result["pages"] == [1, 2, 3]
        assert result["show_first"] is False
        assert result["show_last"] is False

    def test_calculate_pagination_window_first_page(self) -> None:
        """Test pagination window on first page."""
        result = calculate_pagination_window(
            current_page=1, total_pages=20, window_size=5
        )

        assert result["start_page"] == 1
        assert result["end_page"] == 5
        assert result["show_first"] is False
        assert result["show_prev_ellipsis"] is False

    def test_calculate_pagination_window_last_page(self) -> None:
        """Test pagination window on last page."""
        result = calculate_pagination_window(
            current_page=20, total_pages=20, window_size=5
        )

        assert result["start_page"] == 16
        assert result["end_page"] == 20
        assert result["show_last"] is False
        assert result["show_next_ellipsis"] is False

    def test_calculate_pagination_window_edge_ellipsis(self) -> None:
        """Test ellipsis edge cases."""
        # Page 2 should not show prev ellipsis
        result = calculate_pagination_window(
            current_page=3, total_pages=10, window_size=5
        )

        assert result["show_prev_ellipsis"] is False  # start_page is 1

        # Page n-1 should not show next ellipsis
        result = calculate_pagination_window(
            current_page=8, total_pages=10, window_size=5
        )

        assert result["show_next_ellipsis"] is False  # end_page is 10
