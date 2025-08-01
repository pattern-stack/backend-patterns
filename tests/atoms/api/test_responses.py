"""Tests for API response wrappers."""

from typing import Any, TypeVar

import pytest

from pattern_stack.atoms.api.responses import ErrorResponse, PaginatedResponse, SuccessResponse

T = TypeVar("T")


@pytest.mark.unit
class TestPaginatedResponse:
    """Test PaginatedResponse functionality."""

    def test_paginated_response_creation(self):
        """Test creating a PaginatedResponse with basic data."""
        items = [{"id": 1, "name": "Item 1"}, {"id": 2, "name": "Item 2"}]
        response = PaginatedResponse(items=items, total=10, page=1, page_size=2)

        assert response.items == items
        assert response.total == 10
        assert response.page == 1
        assert response.page_size == 2

    def test_paginated_response_calculated_properties(self):
        """Test calculated properties of PaginatedResponse."""
        response = PaginatedResponse(items=[1, 2, 3], total=10, page=2, page_size=3)

        # Total pages should be ceil(10/3) = 4
        assert response.total_pages == 4

        # Page 2 should have next page
        assert response.has_next is True

        # Page 2 should have previous page
        assert response.has_prev is True

    def test_paginated_response_first_page(self):
        """Test PaginatedResponse behavior on first page."""
        response = PaginatedResponse(items=["a", "b"], total=5, page=1, page_size=2)

        assert response.has_prev is False
        assert response.has_next is True
        assert response.total_pages == 3

    def test_paginated_response_last_page(self):
        """Test PaginatedResponse behavior on last page."""
        response = PaginatedResponse(items=["e"], total=5, page=3, page_size=2)

        assert response.has_prev is True
        assert response.has_next is False

    def test_paginated_response_single_page(self):
        """Test PaginatedResponse with only one page."""
        response = PaginatedResponse(items=[1, 2, 3], total=3, page=1, page_size=10)

        assert response.total_pages == 1
        assert response.has_prev is False
        assert response.has_next is False

    def test_paginated_response_empty(self):
        """Test PaginatedResponse with no items."""
        response = PaginatedResponse(items=[], total=0, page=1, page_size=10)

        assert response.items == []
        assert response.total == 0
        assert response.total_pages == 0
        assert response.has_prev is False
        assert response.has_next is False

    def test_paginated_response_generic_types(self):
        """Test that PaginatedResponse works with generic types."""
        # Test with strings
        str_response = PaginatedResponse[str](
            items=["hello", "world"], total=2, page=1, page_size=10
        )
        assert isinstance(str_response.items[0], str)

        # Test with custom objects
        class User:
            def __init__(self, name: str):
                self.name = name

        users = [User("Alice"), User("Bob")]
        user_response = PaginatedResponse[User](
            items=users, total=2, page=1, page_size=10
        )
        assert user_response.items[0].name == "Alice"

    def test_paginated_response_to_dict(self):
        """Test converting PaginatedResponse to dictionary."""
        response = PaginatedResponse(
            items=[{"id": 1}, {"id": 2}], total=5, page=2, page_size=2
        )

        result = response.to_dict()

        assert result["items"] == [{"id": 1}, {"id": 2}]
        assert result["total"] == 5
        assert result["page"] == 2
        assert result["page_size"] == 2
        assert result["total_pages"] == 3
        assert result["has_next"] is True
        assert result["has_prev"] is True


@pytest.mark.unit
class TestErrorResponse:
    """Test ErrorResponse functionality."""

    def test_error_response_basic(self):
        """Test creating basic ErrorResponse."""
        response = ErrorResponse(message="Something went wrong", code="ERR_001")

        assert response.message == "Something went wrong"
        assert response.code == "ERR_001"
        assert response.details is None

    def test_error_response_with_details(self):
        """Test ErrorResponse with additional details."""
        details = {"field": "email", "reason": "invalid format"}
        response = ErrorResponse(
            message="Validation failed", code="VALIDATION_ERROR", details=details
        )

        assert response.message == "Validation failed"
        assert response.code == "VALIDATION_ERROR"
        assert response.details == details

    def test_error_response_to_dict(self):
        """Test converting ErrorResponse to dictionary."""
        response = ErrorResponse(
            message="Not found", code="NOT_FOUND", details={"id": 123}
        )

        result = response.to_dict()

        assert result["message"] == "Not found"
        assert result["code"] == "NOT_FOUND"
        assert result["details"] == {"id": 123}

    def test_error_response_to_dict_no_details(self):
        """Test converting ErrorResponse to dictionary without details."""
        response = ErrorResponse(message="Server error", code="INTERNAL_ERROR")

        result = response.to_dict()

        assert result["message"] == "Server error"
        assert result["code"] == "INTERNAL_ERROR"
        assert "details" not in result  # Should not include None details


@pytest.mark.unit
class TestSuccessResponse:
    """Test SuccessResponse functionality."""

    def test_success_response_with_data(self):
        """Test creating SuccessResponse with data."""
        data = {"user_id": 1, "name": "John"}
        response = SuccessResponse(data=data, message="User created successfully")

        assert response.data == data
        assert response.message == "User created successfully"

    def test_success_response_without_message(self):
        """Test SuccessResponse with default message."""
        response = SuccessResponse(data={"result": "ok"})

        assert response.data == {"result": "ok"}
        assert response.message == "Success"

    def test_success_response_generic_types(self):
        """Test that SuccessResponse works with generic types."""
        # Test with list
        list_response = SuccessResponse[list[int]](
            data=[1, 2, 3], message="Numbers retrieved"
        )
        assert list_response.data == [1, 2, 3]

        # Test with dict
        dict_response = SuccessResponse[dict[str, Any]](
            data={"key": "value"}, message="Config loaded"
        )
        assert dict_response.data["key"] == "value"

    def test_success_response_to_dict(self):
        """Test converting SuccessResponse to dictionary."""
        response = SuccessResponse(data={"id": 42}, message="Entity retrieved")

        result = response.to_dict()

        assert result["data"] == {"id": 42}
        assert result["message"] == "Entity retrieved"

    def test_success_response_with_none_data(self):
        """Test SuccessResponse with None data."""
        response = SuccessResponse(data=None, message="Operation completed")

        assert response.data is None
        assert response.message == "Operation completed"

        result = response.to_dict()
        assert result["data"] is None
        assert result["message"] == "Operation completed"
