"""API atoms for Pattern Stack framework.

This module provides reusable API components including:
- Exception handling
- Pagination utilities
- Response formatting
- API versioning
"""

from .exceptions import (
    APIException,
    BadRequestException,
    ConflictException,
    ForbiddenException,
    InternalServerException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)
from .pagination import PaginatedResponse, PaginationParams, paginate_query
from .responses import ErrorResponse, SuccessResponse, create_error_response, create_success_response
from .versioning import APIVersion, get_api_version, validate_api_version

__all__ = [
    # Exceptions
    "APIException",
    "BadRequestException",
    "ConflictException",
    "ForbiddenException",
    "InternalServerException",
    "NotFoundException",
    "UnauthorizedException",
    "ValidationException",
    # Pagination
    "PaginatedResponse",
    "PaginationParams",
    "paginate_query",
    # Responses
    "ErrorResponse",
    "SuccessResponse",
    "create_error_response",
    "create_success_response",
    # Versioning
    "APIVersion",
    "get_api_version",
    "validate_api_version",
]