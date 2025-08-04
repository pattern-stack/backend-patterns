"""API response utilities."""

import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field


class APIResponse(BaseModel):
    """Base API response model."""

    success: bool = Field(description="Whether the operation was successful")
    message: str = Field(description="Human-readable message")
    data: Any | None = Field(default=None, description="Response data")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Response timestamp"
    )


class SuccessResponse(APIResponse):
    """Success response model."""

    success: bool = Field(default=True, description="Always true for success responses")
    message: str = Field(
        default="Operation completed successfully", description="Success message"
    )


class ErrorResponse(APIResponse):
    """Error response model."""

    success: bool = Field(default=False, description="Always false for error responses")
    data: Any | None = Field(default=None, description="Error data (usually None)")
    error_code: str | None = Field(
        default=None, description="Machine-readable error code"
    )
    details: dict[str, Any] | None = Field(
        default=None, description="Additional error details"
    )


class PaginatedResponse(APIResponse):
    """Paginated response model."""

    success: bool = Field(
        default=True, description="Always true for successful paginated responses"
    )
    message: str = Field(
        default="Data retrieved successfully", description="Success message"
    )
    items: list[Any] = Field(description="List of items")
    meta: dict[str, Any] = Field(description="Pagination metadata")
    links: dict[str, str] | None = Field(
        default=None, description="Pagination navigation links"
    )

    # Override data field to None and provide computed value
    data: None = Field(default=None, exclude=True)

    def model_dump(self, **kwargs: Any) -> dict[str, Any]:
        """Override model_dump to include computed data field."""
        result = super().model_dump(**kwargs)
        result["data"] = {"items": self.items, "meta": self.meta}
        if self.links:
            result["data"]["links"] = self.links
        return result


def create_success_response(
    data: Any,
    message: str = "Operation completed successfully",
    timestamp: datetime | None = None,
) -> dict[str, Any]:
    """Create a standardized success response.

    Args:
        data: Response data
        message: Success message
        timestamp: Response timestamp (defaults to current UTC time)

    Returns:
        Standardized success response dictionary
    """
    if timestamp is None:
        timestamp = datetime.now(UTC)

    response = SuccessResponse(
        data=serialize_response_data(data), message=message, timestamp=timestamp
    )

    return response.model_dump()


def create_error_response(
    message: str,
    error_code: str | None = None,
    details: dict[str, Any] | None = None,
    timestamp: datetime | None = None,
) -> dict[str, Any]:
    """Create a standardized error response.

    Args:
        message: Error message
        error_code: Machine-readable error code
        details: Additional error details
        timestamp: Response timestamp (defaults to current UTC time)

    Returns:
        Standardized error response dictionary
    """
    if timestamp is None:
        timestamp = datetime.now(UTC)

    response = ErrorResponse(
        message=message, error_code=error_code, details=details, timestamp=timestamp
    )

    return response.model_dump(exclude_none=True)


def create_paginated_response(
    items: list[Any],
    meta: dict[str, Any],
    links: dict[str, str] | None = None,
    message: str = "Data retrieved successfully",
    timestamp: datetime | None = None,
) -> dict[str, Any]:
    """Create a standardized paginated response.

    Args:
        items: List of items for current page
        meta: Pagination metadata
        links: Navigation links
        message: Success message
        timestamp: Response timestamp (defaults to current UTC time)

    Returns:
        Standardized paginated response dictionary
    """
    if timestamp is None:
        timestamp = datetime.now(UTC)

    response = PaginatedResponse(
        items=serialize_response_data(items),
        meta=meta,
        links=links,
        message=message,
        timestamp=timestamp,
    )

    return response.model_dump(exclude_none=True)


def serialize_response_data(data: Any) -> Any:
    """Serialize response data for JSON encoding.

    This function handles the serialization of complex data types that are not
    natively JSON serializable, such as datetime objects, Decimal objects,
    and Pydantic models.

    Args:
        data: Data to serialize

    Returns:
        JSON-serializable data
    """
    if data is None:
        return None

    # Handle Pydantic models
    if isinstance(data, BaseModel):
        return serialize_response_data(data.model_dump())

    # Handle dictionaries
    if isinstance(data, dict):
        return {key: serialize_response_data(value) for key, value in data.items()}

    # Handle lists and tuples
    if isinstance(data, (list, tuple)):
        return [serialize_response_data(item) for item in data]

    # Handle datetime objects
    if isinstance(data, datetime):
        return format_datetime(data)

    # Handle Decimal objects
    if isinstance(data, Decimal):
        return format_decimal(data)

    # Handle other types using FastAPI's jsonable_encoder
    try:
        return jsonable_encoder(data)
    except (TypeError, ValueError):
        # If all else fails, convert to string
        return str(data)


def format_datetime(dt: datetime | None) -> str | None:
    """Format datetime object for JSON serialization.

    Args:
        dt: Datetime object to format

    Returns:
        ISO format datetime string or None
    """
    if dt is None:
        return None

    # Ensure timezone awareness (assume UTC if naive)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)

    return dt.isoformat()


def format_decimal(decimal_value: Decimal | None) -> str | None:
    """Format Decimal object for JSON serialization.

    Args:
        decimal_value: Decimal object to format

    Returns:
        String representation of decimal or None
    """
    if decimal_value is None:
        return None

    return str(decimal_value)


class ResponseFormatter:
    """Response formatter for consistent API responses."""

    def __init__(
        self, default_success_message: str = "Operation completed successfully"
    ):
        """Initialize response formatter.

        Args:
            default_success_message: Default message for success responses
        """
        self.default_success_message = default_success_message

    def format_response(
        self,
        data: Any = None,
        success: bool = True,
        message: str | None = None,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Format a generic response.

        Args:
            data: Response data
            success: Whether the operation was successful
            message: Response message
            error_code: Error code (for error responses)
            details: Additional details

        Returns:
            Formatted response dictionary
        """
        if success:
            return self.format_success(data, message)
        return self.format_error(message or "Operation failed", error_code, details)

    def format_success(
        self, data: Any = None, message: str | None = None
    ) -> dict[str, Any]:
        """Format a success response.

        Args:
            data: Response data
            message: Success message

        Returns:
            Formatted success response
        """
        return create_success_response(
            data=data, message=message or self.default_success_message
        )

    def format_error(
        self,
        message: str,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Format an error response.

        Args:
            message: Error message
            error_code: Error code
            details: Additional error details

        Returns:
            Formatted error response
        """
        return create_error_response(
            message=message, error_code=error_code, details=details
        )


class JSONResponseEncoder(json.JSONEncoder):
    """Custom JSON encoder for API responses."""

    def default(self, obj: Any) -> Any:
        """Handle serialization of custom objects.

        Args:
            obj: Object to serialize

        Returns:
            JSON-serializable representation

        Raises:
            TypeError: If object is not serializable
        """
        if isinstance(obj, datetime):
            return format_datetime(obj)

        if isinstance(obj, Decimal):
            return format_decimal(obj)

        if isinstance(obj, BaseModel):
            return obj.model_dump()

        # Let the base class default method raise the TypeError
        return super().default(obj)


def create_response_envelope(
    data: Any = None,
    success: bool = True,
    message: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a response envelope with consistent structure.

    Args:
        data: Response data
        success: Success status
        message: Response message
        metadata: Additional metadata

    Returns:
        Response envelope dictionary
    """
    envelope = {"success": success, "timestamp": datetime.now(UTC).isoformat()}

    if message is not None:
        envelope["message"] = message

    if data is not None:
        envelope["data"] = serialize_response_data(data)

    if metadata is not None:
        envelope["metadata"] = metadata

    return envelope


def validate_response_structure(response: dict[str, Any]) -> bool:
    """Validate that a response follows the expected structure.

    Args:
        response: Response dictionary to validate

    Returns:
        True if response structure is valid
    """
    required_fields = {"success", "timestamp"}

    # Check required fields
    if not all(field in response for field in required_fields):
        return False

    # Validate field types
    if not isinstance(response["success"], bool):
        return False

    if not isinstance(response["timestamp"], (str, datetime)):
        return False

    # Optional fields validation
    return not ("message" in response and not isinstance(response["message"], str))


class ResponseCache:
    """Cache for response serialization to improve performance."""

    def __init__(self, max_size: int = 1000):
        """Initialize response cache.

        Args:
            max_size: Maximum number of cached responses
        """
        self.cache: dict[str, Any] = {}
        self.max_size = max_size

    def get_cache_key(self, data: Any) -> str:
        """Generate cache key for data.

        Args:
            data: Data to generate key for

        Returns:
            Cache key string
        """
        try:
            # Use JSON serialization with sorted keys for consistent hashing
            import json
            from hashlib import sha256
            
            # Serialize data to JSON with sorted keys for consistency
            json_str = json.dumps(
                data, 
                sort_keys=True, 
                default=str,  # Convert non-serializable objects to strings
                separators=(',', ':')  # Compact format
            )
            # Use SHA256 for reliable hashing
            return sha256(json_str.encode('utf-8')).hexdigest()
        except (TypeError, ValueError, json.JSONEncodeError):
            # Fallback to object ID for non-serializable objects
            return f"obj_{id(data)}"

    def get_cached_response(self, data: Any) -> Any | None:
        """Get cached serialized response.

        Args:
            data: Data to look up

        Returns:
            Cached response or None
        """
        key = self.get_cache_key(data)
        return self.cache.get(key)

    def cache_response(self, data: Any, serialized: Any) -> None:
        """Cache serialized response.

        Args:
            data: Original data
            serialized: Serialized response
        """
        if len(self.cache) >= self.max_size:
            # Simple LRU: remove oldest entry
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]

        key = self.get_cache_key(data)
        self.cache[key] = serialized

    def clear_cache(self) -> None:
        """Clear the response cache."""
        self.cache.clear()
