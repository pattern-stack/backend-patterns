"""API atoms for Pattern Stack framework.

This module provides reusable API components including:
- Exception handling
- Pagination utilities
- Response formatting
- API versioning
"""

from pattern_stack.atoms.api.exceptions import (
    APIException,
    BadRequestException,
    ConflictException,
    ForbiddenException,
    InternalServerErrorException,
    NotFoundException,
    TooManyRequestsException,
    UnauthorizedException,
    UnprocessableEntityException,
    ValidationException,
)
from pattern_stack.atoms.api.pagination import (
    PaginationParams,
    PaginationResult,
    create_paginated_response,
    paginate_query,
)
from pattern_stack.atoms.api.permissions import (
    FieldVisibility,
    admin_field,
    agent_field,
    internal_field,
    owner_field,
    public_field,
    visible_to,
)
from pattern_stack.atoms.api.responses import (
    APIResponse,
    ErrorResponse,
    SuccessResponse,
    create_error_response,
    create_success_response,
)
from pattern_stack.atoms.api.versioning import APIVersion, get_api_version

__all__ = [
    "APIException",
    "APIResponse",
    "APIVersion",
    "BadRequestException",
    "ConflictException",
    "ErrorResponse",
    "FieldVisibility",
    "ForbiddenException",
    "InternalServerErrorException",
    "NotFoundException",
    "PaginationParams",
    "PaginationResult",
    "SuccessResponse",
    "TooManyRequestsException",
    "UnauthorizedException",
    "UnprocessableEntityException",
    "ValidationException",
    "admin_field",
    "agent_field",
    "create_error_response",
    "create_paginated_response",
    "create_success_response",
    "get_api_version",
    "internal_field",
    "owner_field",
    "paginate_query",
    "public_field",
    "visible_to",
]
