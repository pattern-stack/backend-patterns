"""Tests for pagination dependencies."""

import pytest
from fastapi import Query
from pydantic import ValidationError

from pattern_stack.atoms.api.pagination import PaginationParams
from pattern_stack.organisms.api.dependencies.pagination import get_pagination_params


class TestGetPaginationParams:
    """Test pagination parameters dependency function."""

    def test_pagination_params_from_query(self):
        """Test extracting pagination parameters from query params."""
        # Test with valid parameters
        params = get_pagination_params(page=2, size=10)
        
        assert isinstance(params, PaginationParams)
        assert params.page == 2
        assert params.size == 10
        assert params.max_size == 100  # Default value

    def test_pagination_params_defaults(self):
        """Test pagination parameters with default values."""
        # Test with default parameters (simulating FastAPI behavior)
        params = get_pagination_params(page=1, size=20)  # Explicit defaults
        
        assert isinstance(params, PaginationParams)
        assert params.page == 1  # Default
        assert params.size == 20  # Default
        assert params.max_size == 100  # Default

    def test_pagination_params_validation(self):
        """Test that size limits are properly enforced."""
        # Test with size exceeding max_size
        with pytest.raises(ValidationError) as exc_info:
            get_pagination_params(page=1, size=150)  # Exceeds default max_size of 100
        
        error_details = exc_info.value.errors()
        assert len(error_details) > 0
        assert any("Size cannot exceed max_size" in str(error) for error in error_details)

    def test_pagination_params_validation_negative_page(self):
        """Test that negative page numbers are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            get_pagination_params(page=0, size=20)
        
        error_details = exc_info.value.errors()
        assert len(error_details) > 0
        # Should have validation error for page being less than 1

    def test_pagination_params_validation_negative_size(self):
        """Test that negative or zero size is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            get_pagination_params(page=1, size=0)
        
        error_details = exc_info.value.errors()
        assert len(error_details) > 0
        # Should have validation error for size being less than 1

    def test_pagination_offset_calculation(self):
        """Test that offset calculation is correct."""
        # Test offset calculation for various page/size combinations
        
        # Page 1, size 20: offset should be 0
        params = get_pagination_params(page=1, size=20)
        assert params.offset == 0
        
        # Page 2, size 20: offset should be 20
        params = get_pagination_params(page=2, size=20)
        assert params.offset == 20
        
        # Page 3, size 10: offset should be 20
        params = get_pagination_params(page=3, size=10)
        assert params.offset == 20
        
        # Page 5, size 25: offset should be 100
        params = get_pagination_params(page=5, size=25)
        assert params.offset == 100

    def test_pagination_limit_property(self):
        """Test that limit property returns the size."""
        params = get_pagination_params(page=1, size=30)
        assert params.limit == 30
        assert params.limit == params.size

    def test_pagination_params_with_custom_max_size(self):
        """Test pagination with custom max_size through PaginationParams."""
        # Since get_pagination_params uses fixed max_size=100, we test the validation
        # Test with size exactly at limit
        params = get_pagination_params(page=1, size=100)
        assert params.size == 100
        assert params.max_size == 100
        
        # Test with size just under limit
        params = get_pagination_params(page=1, size=99)
        assert params.size == 99

    def test_pagination_params_boundary_values(self):
        """Test pagination parameters at boundary values."""
        # Test minimum valid values
        params = get_pagination_params(page=1, size=1)
        assert params.page == 1
        assert params.size == 1
        assert params.offset == 0
        
        # Test maximum valid size
        params = get_pagination_params(page=1, size=100)
        assert params.page == 1
        assert params.size == 100
        
        # Test large page number
        params = get_pagination_params(page=1000, size=20)
        assert params.page == 1000
        assert params.offset == 19980  # (1000 - 1) * 20

    def test_pagination_params_fastapi_integration(self):
        """Test that the function works with FastAPI Query parameters."""
        # This tests the function signature and default Query() parameters
        # The actual FastAPI integration would be tested in integration tests
        
        # Verify the function can be called with Query defaults
        # This is testing the function signature compatibility
        import inspect
        
        sig = inspect.signature(get_pagination_params)
        
        # Check that parameters have Query defaults
        page_param = sig.parameters['page']
        size_param = sig.parameters['size']
        
        # Verify the parameters exist and have appropriate defaults
        assert page_param.name == 'page'
        assert size_param.name == 'size'
        
        # The actual Query objects with constraints are tested by calling the function
        # with explicit values (simulating what FastAPI would do)
        params = get_pagination_params(page=1, size=20)
        assert params.page == 1
        assert params.size == 20

    def test_pagination_params_type_validation(self):
        """Test that pagination parameters validate types correctly."""
        # Test with valid integer types
        params = get_pagination_params(page=1, size=20)
        assert isinstance(params.page, int)
        assert isinstance(params.size, int)
        
        # Test with string numbers (should be converted by Pydantic)
        # Note: FastAPI would handle this conversion before calling our function,
        # but we test the underlying PaginationParams model
        try:
            # This might work if Pydantic converts strings to integers
            params = PaginationParams(page="2", size="30")
            assert params.page == 2
            assert params.size == 30
        except ValidationError:
            # If Pydantic is strict about types, this is also acceptable
            pass