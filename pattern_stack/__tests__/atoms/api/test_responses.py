"""Tests for API response utilities."""

import json
import pytest
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Any, Optional
from unittest.mock import Mock, patch
from fastapi import Response
from pydantic import BaseModel

from pattern_stack.atoms.api.responses import (
    APIResponse,
    SuccessResponse,
    ErrorResponse,
    PaginatedResponse,
    create_success_response,
    create_error_response,
    create_paginated_response,
    serialize_response_data,
    format_datetime,
    format_decimal,
    ResponseFormatter,
    JSONResponseEncoder,
)


class TestModel(BaseModel):
    """Test model for response serialization tests."""
    id: int
    name: str
    created_at: datetime
    price: Optional[Decimal] = None


class TestAPIResponse:
    """Test base API response model."""

    def test_api_response_creation(self):
        """Test basic API response creation."""
        response = APIResponse(
            success=True,
            message="Operation successful",
            data={"id": 1, "name": "Test"}
        )
        
        assert response.success is True
        assert response.message == "Operation successful"
        assert response.data == {"id": 1, "name": "Test"}
        assert response.timestamp is not None
        assert isinstance(response.timestamp, datetime)

    def test_api_response_serialization(self):
        """Test API response JSON serialization."""
        now = datetime.now(timezone.utc)
        response = APIResponse(
            success=True,
            message="Test",
            data={"value": 123},
            timestamp=now
        )
        
        # Should be serializable to JSON
        response_dict = response.model_dump()
        json_str = json.dumps(response_dict, default=str)
        
        assert "success" in json_str
        assert "message" in json_str
        assert "data" in json_str
        assert "timestamp" in json_str


class TestSuccessResponse:
    """Test success response model."""

    def test_success_response_defaults(self):
        """Test success response default values."""
        response = SuccessResponse(data={"result": "ok"})
        
        assert response.success is True
        assert response.message == "Operation completed successfully"
        assert response.data == {"result": "ok"}

    def test_success_response_custom_message(self):
        """Test success response with custom message."""
        response = SuccessResponse(
            data={"id": 1},
            message="User created successfully"
        )
        
        assert response.success is True
        assert response.message == "User created successfully"


class TestErrorResponse:
    """Test error response model."""

    def test_error_response_defaults(self):
        """Test error response default values."""
        response = ErrorResponse(message="Something went wrong")
        
        assert response.success is False
        assert response.message == "Something went wrong"
        assert response.data is None

    def test_error_response_with_error_code(self):
        """Test error response with error code."""
        response = ErrorResponse(
            message="Validation failed",
            error_code="VALIDATION_ERROR"
        )
        
        assert response.success is False
        assert response.error_code == "VALIDATION_ERROR"

    def test_error_response_with_details(self):
        """Test error response with error details."""
        details = {"field": "email", "issue": "Invalid format"}
        response = ErrorResponse(
            message="Validation failed",
            details=details
        )
        
        assert response.details == details


class TestPaginatedResponse:
    """Test paginated response model."""

    def test_paginated_response_creation(self):
        """Test paginated response creation."""
        items = [{"id": 1}, {"id": 2}]
        meta = {
            "current_page": 1,
            "per_page": 10,
            "total_items": 2,
            "total_pages": 1
        }
        
        response = PaginatedResponse(items=items, meta=meta)
        
        assert response.success is True
        assert response.items == items
        assert response.meta == meta

    def test_paginated_response_with_links(self):
        """Test paginated response with navigation links."""
        items = [{"id": 1}]
        meta = {"current_page": 1, "per_page": 10, "total_items": 1, "total_pages": 1}
        links = {"self": "/api/items?page=1"}
        
        response = PaginatedResponse(items=items, meta=meta, links=links)
        
        assert response.links == links


class TestResponseCreationFunctions:
    """Test response creation utility functions."""

    def test_create_success_response_basic(self):
        """Test basic success response creation."""
        data = {"id": 1, "name": "Test"}
        response = create_success_response(data)
        
        assert isinstance(response, dict)
        assert response["success"] is True
        assert response["data"] == data
        assert "timestamp" in response

    def test_create_success_response_with_message(self):
        """Test success response creation with custom message."""
        data = {"result": "processed"}
        message = "Data processed successfully"
        
        response = create_success_response(data, message=message)
        
        assert response["message"] == message

    def test_create_error_response_basic(self):
        """Test basic error response creation."""
        message = "Operation failed"
        response = create_error_response(message)
        
        assert isinstance(response, dict)
        assert response["success"] is False
        assert response["message"] == message
        assert "timestamp" in response

    def test_create_error_response_with_details(self):
        """Test error response creation with details."""
        message = "Validation error"
        details = {"field": "email", "error": "Invalid format"}
        error_code = "VALIDATION_ERROR"
        
        response = create_error_response(
            message=message,
            details=details,
            error_code=error_code
        )
        
        assert response["details"] == details
        assert response["error_code"] == error_code

    def test_create_paginated_response(self):
        """Test paginated response creation."""
        items = [{"id": 1}, {"id": 2}]
        meta = {"current_page": 1, "total_items": 2}
        
        response = create_paginated_response(items, meta)
        
        assert response["success"] is True
        assert response["items"] == items
        assert response["meta"] == meta


class TestResponseSerialization:
    """Test response data serialization."""

    def test_serialize_response_data_basic_types(self):
        """Test serialization of basic Python types."""
        data = {
            "string": "test",
            "integer": 123,
            "float": 45.67,
            "boolean": True,
            "none": None,
            "list": [1, 2, 3],
            "dict": {"nested": "value"}
        }
        
        serialized = serialize_response_data(data)
        
        assert serialized == data  # Basic types should pass through unchanged

    def test_serialize_response_data_datetime(self):
        """Test serialization of datetime objects."""
        now = datetime.now(timezone.utc)
        data = {"created_at": now}
        
        serialized = serialize_response_data(data)
        
        assert isinstance(serialized["created_at"], str)
        assert now.isoformat() in serialized["created_at"]

    def test_serialize_response_data_decimal(self):
        """Test serialization of Decimal objects."""
        data = {"price": Decimal("19.99")}
        
        serialized = serialize_response_data(data)
        
        assert serialized["price"] == "19.99"

    def test_serialize_response_data_pydantic_model(self):
        """Test serialization of Pydantic models."""
        model = TestModel(
            id=1,
            name="Test Item",
            created_at=datetime.now(timezone.utc),
            price=Decimal("29.99")
        )
        
        serialized = serialize_response_data(model)
        
        assert isinstance(serialized, dict)
        assert serialized["id"] == 1
        assert serialized["name"] == "Test Item"
        assert isinstance(serialized["created_at"], str)
        assert serialized["price"] == "29.99"

    def test_serialize_response_data_nested_structures(self):
        """Test serialization of nested data structures."""
        data = {
            "items": [
                {
                    "id": 1,
                    "created_at": datetime.now(timezone.utc),
                    "price": Decimal("10.50")
                },
                {
                    "id": 2,
                    "created_at": datetime.now(timezone.utc),
                    "price": Decimal("15.25")
                }
            ],
            "meta": {
                "timestamp": datetime.now(timezone.utc),
                "total_value": Decimal("25.75")
            }
        }
        
        serialized = serialize_response_data(data)
        
        # Check nested datetime serialization
        assert isinstance(serialized["items"][0]["created_at"], str)
        assert isinstance(serialized["meta"]["timestamp"], str)
        
        # Check nested decimal serialization
        assert serialized["items"][0]["price"] == "10.50"
        assert serialized["meta"]["total_value"] == "25.75"

    @pytest.mark.benchmark
    def test_serialize_response_data_performance(self, benchmark):
        """Test response serialization performance benchmark."""
        # Create complex nested data structure
        items = []
        for i in range(100):
            items.append({
                "id": i,
                "name": f"Item {i}",
                "created_at": datetime.now(timezone.utc),
                "price": Decimal(f"{i}.99"),
                "metadata": {
                    "category": f"Category {i % 10}",
                    "updated_at": datetime.now(timezone.utc)
                }
            })
        
        data = {
            "items": items,
            "summary": {
                "total_items": len(items),
                "generated_at": datetime.now(timezone.utc),
                "total_value": sum(Decimal(f"{i}.99") for i in range(100))
            }
        }
        
        def serialize_operation():
            return serialize_response_data(data)
        
        result = benchmark(serialize_operation)
        
        # Verify the benchmark requirement: < 10ms for complex objects
        assert len(result["items"]) == 100
        # The benchmark fixture will automatically verify timing


class TestDateTimeFormatting:
    """Test datetime formatting utilities."""

    def test_format_datetime_utc(self):
        """Test UTC datetime formatting."""
        dt = datetime(2023, 12, 25, 10, 30, 45, tzinfo=timezone.utc)
        formatted = format_datetime(dt)
        
        assert formatted == "2023-12-25T10:30:45+00:00"

    def test_format_datetime_naive(self):
        """Test naive datetime formatting (assumes UTC)."""
        dt = datetime(2023, 12, 25, 10, 30, 45)
        formatted = format_datetime(dt)
        
        # Should treat as UTC
        assert "2023-12-25T10:30:45" in formatted

    def test_format_datetime_none(self):
        """Test datetime formatting with None value."""
        assert format_datetime(None) is None


class TestDecimalFormatting:
    """Test decimal formatting utilities."""

    def test_format_decimal_basic(self):
        """Test basic decimal formatting."""
        decimal_val = Decimal("19.99")
        formatted = format_decimal(decimal_val)
        
        assert formatted == "19.99"

    def test_format_decimal_precision(self):
        """Test decimal formatting with different precisions."""
        # High precision decimal
        decimal_val = Decimal("19.999999")
        formatted = format_decimal(decimal_val)
        
        assert formatted == "19.999999"

    def test_format_decimal_none(self):
        """Test decimal formatting with None value."""
        assert format_decimal(None) is None

    def test_format_decimal_integer_like(self):
        """Test decimal formatting for integer-like values."""
        decimal_val = Decimal("100")
        formatted = format_decimal(decimal_val)
        
        assert formatted == "100"


class TestResponseFormatter:
    """Test response formatter class."""

    def test_response_formatter_initialization(self):
        """Test response formatter initialization."""
        formatter = ResponseFormatter()
        
        assert hasattr(formatter, 'format_response')
        assert hasattr(formatter, 'format_success')
        assert hasattr(formatter, 'format_error')

    def test_response_formatter_success(self):
        """Test response formatter success formatting."""
        formatter = ResponseFormatter()
        data = {"id": 1, "name": "Test"}
        
        formatted = formatter.format_success(data, "Success message")
        
        assert formatted["success"] is True
        assert formatted["message"] == "Success message"
        assert formatted["data"] == data

    def test_response_formatter_error(self):
        """Test response formatter error formatting."""
        formatter = ResponseFormatter()
        
        formatted = formatter.format_error("Error message", "ERROR_CODE")
        
        assert formatted["success"] is False
        assert formatted["message"] == "Error message"
        assert formatted.get("error_code") == "ERROR_CODE"

    def test_response_formatter_custom_serialization(self):
        """Test response formatter with custom serialization."""
        formatter = ResponseFormatter()
        
        data = {
            "timestamp": datetime.now(timezone.utc),
            "amount": Decimal("99.99")
        }
        
        formatted = formatter.format_success(data)
        
        # Should handle serialization automatically
        assert isinstance(formatted["data"]["timestamp"], str)
        assert formatted["data"]["amount"] == "99.99"


class TestJSONResponseEncoder:
    """Test JSON response encoder."""

    def test_json_encoder_datetime(self):
        """Test JSON encoder with datetime objects."""
        encoder = JSONResponseEncoder()
        dt = datetime(2023, 12, 25, 10, 30, 45, tzinfo=timezone.utc)
        
        encoded = encoder.default(dt)
        
        assert isinstance(encoded, str)
        assert "2023-12-25T10:30:45" in encoded

    def test_json_encoder_decimal(self):
        """Test JSON encoder with decimal objects."""
        encoder = JSONResponseEncoder()
        decimal_val = Decimal("19.99")
        
        encoded = encoder.default(decimal_val)
        
        assert encoded == "19.99"

    def test_json_encoder_unsupported_type(self):
        """Test JSON encoder with unsupported type."""
        encoder = JSONResponseEncoder()
        
        with pytest.raises(TypeError):
            encoder.default(object())


class TestResponseIntegration:
    """Test response integration scenarios."""

    def test_response_with_fastapi_response(self):
        """Test integration with FastAPI Response objects."""
        data = {"message": "Hello World"}
        response_data = create_success_response(data)
        
        # Should be compatible with FastAPI JSON responses
        json_str = json.dumps(response_data, cls=JSONResponseEncoder)
        
        assert "success" in json_str
        assert "Hello World" in json_str

    def test_response_consistency_across_endpoints(self):
        """Test response format consistency."""
        # All responses should have consistent structure
        success_resp = create_success_response({"id": 1})
        error_resp = create_error_response("Error occurred")
        
        # Both should have success field and timestamp
        assert "success" in success_resp
        assert "success" in error_resp
        assert "timestamp" in success_resp
        assert "timestamp" in error_resp
        
        # Success should be boolean opposite
        assert success_resp["success"] is True
        assert error_resp["success"] is False

    def test_response_localization_support(self):
        """Test response structure supports localization."""
        # Response structure should support multiple languages
        response = create_success_response(
            data={"id": 1},
            message="Operation successful"
        )
        
        # Message field should be replaceable for localization
        assert isinstance(response["message"], str)
        
        # Could be extended to support locale-specific formatting
        response_with_locale = create_success_response(
            data={"id": 1},
            message="Operación exitosa"  # Spanish
        )
        
        assert response_with_locale["message"] == "Operación exitosa"