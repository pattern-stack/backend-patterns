"""Tests for pagination validators."""

import pytest

from pattern_stack.atoms.validators.pagination import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    validate_page,
    validate_page_size,
    validate_pagination_params,
)


@pytest.mark.unit
class TestValidatePage:
    """Test validate_page function."""

    def test_validate_page_valid_values(self):
        """Test validate_page with valid page numbers."""
        assert validate_page(1) == 1
        assert validate_page(2) == 2
        assert validate_page(100) == 100
        assert validate_page(10000) == 10000

    def test_validate_page_invalid_values(self):
        """Test validate_page with invalid page numbers."""
        # Zero or negative
        with pytest.raises(ValueError, match="Page must be a positive integer"):
            validate_page(0)

        with pytest.raises(ValueError, match="Page must be a positive integer"):
            validate_page(-1)

        with pytest.raises(ValueError, match="Page must be a positive integer"):
            validate_page(-100)

    def test_validate_page_type_validation(self):
        """Test validate_page with invalid types."""
        # String that can be converted
        assert validate_page("5") == 5
        assert validate_page("100") == 100

        # Invalid string
        with pytest.raises(ValueError, match="Page must be a valid integer"):
            validate_page("abc")

        # Float
        with pytest.raises(ValueError, match="Page must be a valid integer"):
            validate_page(1.5)

        # None
        with pytest.raises(ValueError, match="Page must be a valid integer"):
            validate_page(None)

    def test_validate_page_edge_cases(self):
        """Test validate_page edge cases."""
        # Minimum valid value
        assert validate_page(1) == 1

        # Large values
        assert validate_page(999999) == 999999

        # String with whitespace
        assert validate_page(" 10 ") == 10


@pytest.mark.unit
class TestValidatePageSize:
    """Test validate_page_size function."""

    def test_validate_page_size_valid_values(self):
        """Test validate_page_size with valid sizes."""
        assert validate_page_size(1) == 1
        assert validate_page_size(10) == 10
        assert validate_page_size(20) == 20
        assert validate_page_size(50) == 50
        assert validate_page_size(100) == 100

    def test_validate_page_size_invalid_values(self):
        """Test validate_page_size with invalid sizes."""
        # Zero or negative
        with pytest.raises(
            ValueError, match=f"Page size must be between 1 and {MAX_PAGE_SIZE}"
        ):
            validate_page_size(0)

        with pytest.raises(
            ValueError, match=f"Page size must be between 1 and {MAX_PAGE_SIZE}"
        ):
            validate_page_size(-1)

        # Too large
        with pytest.raises(
            ValueError, match=f"Page size must be between 1 and {MAX_PAGE_SIZE}"
        ):
            validate_page_size(101)

        with pytest.raises(
            ValueError, match=f"Page size must be between 1 and {MAX_PAGE_SIZE}"
        ):
            validate_page_size(1000)

    def test_validate_page_size_type_validation(self):
        """Test validate_page_size with invalid types."""
        # String that can be converted
        assert validate_page_size("20") == 20
        assert validate_page_size("50") == 50

        # Invalid string
        with pytest.raises(ValueError, match="Page size must be a valid integer"):
            validate_page_size("xyz")

        # Float
        with pytest.raises(ValueError, match="Page size must be a valid integer"):
            validate_page_size(20.5)

        # None
        with pytest.raises(ValueError, match="Page size must be a valid integer"):
            validate_page_size(None)

    def test_validate_page_size_edge_cases(self):
        """Test validate_page_size edge cases."""
        # Minimum and maximum valid values
        assert validate_page_size(1) == 1
        assert validate_page_size(MAX_PAGE_SIZE) == MAX_PAGE_SIZE

        # String with whitespace
        assert validate_page_size(" 25 ") == 25

    def test_validate_page_size_constants(self):
        """Test that constants are properly defined."""
        assert MAX_PAGE_SIZE == 100
        assert DEFAULT_PAGE_SIZE == 20


@pytest.mark.unit
class TestValidatePaginationParams:
    """Test validate_pagination_params function."""

    def test_validate_pagination_params_valid_values(self):
        """Test validate_pagination_params with valid parameters."""
        # Both provided
        result = validate_pagination_params(page=2, page_size=30)
        assert result == {"page": 2, "page_size": 30}

        # Different valid values
        result = validate_pagination_params(page=10, page_size=5)
        assert result == {"page": 10, "page_size": 5}

    def test_validate_pagination_params_defaults(self):
        """Test validate_pagination_params with default values."""
        # No parameters provided
        result = validate_pagination_params()
        assert result == {"page": 1, "page_size": DEFAULT_PAGE_SIZE}

        # Only page provided
        result = validate_pagination_params(page=3)
        assert result == {"page": 3, "page_size": DEFAULT_PAGE_SIZE}

        # Only page_size provided
        result = validate_pagination_params(page_size=50)
        assert result == {"page": 1, "page_size": 50}

    def test_validate_pagination_params_none_values(self):
        """Test validate_pagination_params with None values."""
        # None values should use defaults
        result = validate_pagination_params(page=None, page_size=None)
        assert result == {"page": 1, "page_size": DEFAULT_PAGE_SIZE}

        # Mixed None and valid
        result = validate_pagination_params(page=5, page_size=None)
        assert result == {"page": 5, "page_size": DEFAULT_PAGE_SIZE}

        result = validate_pagination_params(page=None, page_size=15)
        assert result == {"page": 1, "page_size": 15}

    def test_validate_pagination_params_string_conversion(self):
        """Test validate_pagination_params with string values."""
        # Strings that can be converted
        result = validate_pagination_params(page="3", page_size="25")
        assert result == {"page": 3, "page_size": 25}

        # Mixed types
        result = validate_pagination_params(page=7, page_size="40")
        assert result == {"page": 7, "page_size": 40}

    def test_validate_pagination_params_invalid_values(self):
        """Test validate_pagination_params with invalid values."""
        # Invalid page
        with pytest.raises(ValueError, match="Page must be a positive integer"):
            validate_pagination_params(page=0, page_size=20)

        # Invalid page_size
        with pytest.raises(
            ValueError, match=f"Page size must be between 1 and {MAX_PAGE_SIZE}"
        ):
            validate_pagination_params(page=1, page_size=200)

        # Both invalid
        with pytest.raises(ValueError, match="Page must be a positive integer"):
            validate_pagination_params(page=-1, page_size=0)

        # Invalid types
        with pytest.raises(ValueError, match="Page must be a valid integer"):
            validate_pagination_params(page="abc", page_size=20)

        with pytest.raises(ValueError, match="Page size must be a valid integer"):
            validate_pagination_params(page=1, page_size="xyz")

    def test_validate_pagination_params_edge_cases(self):
        """Test validate_pagination_params edge cases."""
        # Minimum valid values
        result = validate_pagination_params(page=1, page_size=1)
        assert result == {"page": 1, "page_size": 1}

        # Maximum page_size
        result = validate_pagination_params(page=1, page_size=MAX_PAGE_SIZE)
        assert result == {"page": 1, "page_size": MAX_PAGE_SIZE}

        # Large page number
        result = validate_pagination_params(page=999999, page_size=10)
        assert result == {"page": 999999, "page_size": 10}

        # Empty strings should use defaults
        result = validate_pagination_params(page="", page_size="")
        assert result == {"page": 1, "page_size": DEFAULT_PAGE_SIZE}
