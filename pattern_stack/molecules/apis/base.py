"""Base API class for entity APIs with permission checking and response shaping.

This module provides the abstract base class that all entity APIs should extend.
It enforces permission checking and provides utilities for response handling.
"""

from abc import ABC, abstractmethod
from typing import Any

from pattern_stack.atoms.api.exceptions import (
    ForbiddenException,
    NotFoundException,
)
from pattern_stack.atoms.api.pagination import PaginationParams


class EntityAPIBase(ABC):
    """Base class for entity APIs with permission checking and response utilities.

    This abstract base class provides:
    - Abstract permission checking interface
    - Response shaping based on viewer permissions
    - Pagination parameter validation
    - Standardized error handling

    All entity APIs should extend this class and implement the check_permissions method.
    """

    @abstractmethod
    async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
        """Check if user can perform operation on resource.

        This method must be implemented by concrete API classes to enforce
        their specific permission model.

        Args:
            operation: The operation being attempted (e.g., "read", "write", "delete")
            user: The user attempting the operation
            resource: The resource being accessed (can be None for collection operations)

        Returns:
            True if the operation is allowed, False otherwise

        Example:
            >>> async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
            ...     if not user:
            ...         return False
            ...     if operation == "read":
            ...         return True  # Allow all authenticated users to read
            ...     return user.role == "admin"  # Only admins can write
        """

    def shape_response(self, data: Any, viewer: Any) -> dict[str, Any]:
        """Shape response data based on viewer permissions.

        This method filters the response data to only include fields that the viewer
        is allowed to see. Concrete classes can override get_visible_fields to
        customize field visibility.

        Args:
            data: The raw data to be shaped (dict, list, or any serializable object)
            viewer: The user viewing the data

        Returns:
            Dictionary containing the shaped response data

        Example:
            >>> shaped = api.shape_response(user_data, current_user)
            >>> # shaped["data"] contains only fields visible to current_user
        """
        if data is None:
            return {"data": None}

        # Get visible fields for this viewer
        visible_fields = self.get_visible_fields(viewer)

        filtered_data: Any
        if isinstance(data, dict):
            # Filter dictionary to only include visible fields
            if visible_fields:
                filtered_data = {
                    key: value for key, value in data.items() if key in visible_fields
                }
            else:
                # If no visible fields specified, return all data
                filtered_data = data.copy()
        elif isinstance(data, list):
            # For lists, shape each item
            filtered_data = [
                self._filter_item_fields(item, visible_fields) for item in data
            ]
        else:
            # For other types, attempt to convert to dict if possible
            if hasattr(data, "__dict__"):
                item_dict = {
                    key: value
                    for key, value in data.__dict__.items()
                    if not key.startswith("_")
                }
                filtered_data = self._filter_item_fields(item_dict, visible_fields)
            else:
                # Fallback: return as-is
                filtered_data = data

        return {"data": filtered_data}

    def get_visible_fields(self, viewer: Any) -> list[str]:
        """Get list of fields visible to the viewer.

        Override this method in concrete classes to implement field-level permissions.
        Default implementation returns empty list (no filtering).

        Args:
            viewer: The user viewing the data

        Returns:
            List of field names that should be visible to the viewer

        Example:
            >>> def get_visible_fields(self, viewer: Any) -> List[str]:
            ...     if getattr(viewer, "role", None) == "admin":
            ...         return ["id", "email", "name", "internal_notes"]
            ...     return ["id", "name"]
        """
        return []  # Empty list means no filtering (show all fields)

    def _filter_item_fields(self, item: Any, visible_fields: list[str]) -> Any:
        """Filter fields in a single item.

        Args:
            item: The item to filter
            visible_fields: List of visible field names

        Returns:
            Filtered item
        """
        if not visible_fields:
            return item

        if isinstance(item, dict):
            return {key: value for key, value in item.items() if key in visible_fields}
        return item

    def validate_pagination(self, params: PaginationParams) -> PaginationParams:
        """Validate pagination parameters.

        This method validates pagination parameters and can apply additional
        business rules or limits.

        Args:
            params: Pagination parameters to validate

        Returns:
            Validated pagination parameters

        Raises:
            ValueError: If parameters are invalid

        Example:
            >>> params = PaginationParams(page=1, size=20)
            >>> validated = api.validate_pagination(params)
        """
        # PaginationParams already validates basic constraints in its constructor
        # We can add additional validation here if needed

        # Additional validation can be added here
        if params.page < 1:
            raise ValueError("Page number must be 1 or greater")

        if params.size < 1:
            raise ValueError("Page size must be 1 or greater")

        if params.size > params.max_size:
            raise ValueError(f"Page size cannot exceed {params.max_size}")

        return params

    def handle_not_found(
        self, message: str = "Resource not found"
    ) -> NotFoundException:
        """Handle not found errors with standardized response.

        Args:
            message: Custom error message

        Returns:
            NotFoundException with standardized format

        Example:
            >>> if not user:
            ...     raise api.handle_not_found("User not found")
        """
        return NotFoundException(message=message)

    def handle_permission_denied(
        self, message: str = "Access denied"
    ) -> ForbiddenException:
        """Handle permission denied errors with standardized response.

        Args:
            message: Custom error message

        Returns:
            ForbiddenException with standardized format

        Example:
            >>> if not await api.check_permissions("delete", user, resource):
            ...     raise api.handle_permission_denied("Cannot delete this resource")
        """
        return ForbiddenException(message=message)
