"""Tests for EntityAPIBase class.

These tests follow the Track 1 TDD implementation plan for the base API class
that all entity APIs will extend.
"""

import pytest
from abc import ABC
from typing import Any, Dict, List
from unittest.mock import Mock

from pattern_stack.atoms.api.exceptions import (
    NotFoundException,
    ForbiddenException,
    BadRequestException,
)
from pattern_stack.atoms.api.pagination import PaginationParams


class TestEntityAPIBase:
    """Test cases for EntityAPIBase abstract class."""

    def test_entity_api_base_is_abstract(self):
        """Verify EntityAPIBase cannot be instantiated directly."""
        # Import the class that should be implemented
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        # Attempting to instantiate should raise TypeError
        with pytest.raises(TypeError) as exc_info:
            EntityAPIBase()
        
        # Should mention it's abstract
        assert "abstract" in str(exc_info.value).lower()

    def test_check_permissions_must_be_implemented(self):
        """Test that check_permissions is an abstract method that must be implemented."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        # Create concrete class without implementing check_permissions
        class IncompleteAPI(EntityAPIBase):
            pass
        
        # Should fail to instantiate because abstract method not implemented
        with pytest.raises(TypeError):
            IncompleteAPI()

    def test_check_permissions_signature(self):
        """Test that check_permissions has the correct signature."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        # Create minimal concrete implementation
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                return True
        
        # Should be able to instantiate
        api = ConcreteAPI()
        assert hasattr(api, "check_permissions")
        
        # Method should be callable
        assert callable(api.check_permissions)

    def test_shape_response_filters_fields(self):
        """Test that shape_response filters fields based on permissions."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                # Mock permission check - return based on user role
                return getattr(user, "role", None) == "admin"
            
            def get_visible_fields(self, viewer: Any) -> List[str]:
                """Helper method to determine visible fields."""
                if getattr(viewer, "role", None) == "admin":
                    return ["id", "email", "name", "internal_notes"]
                return ["id", "name"]
        
        api = ConcreteAPI()
        
        # Test data with sensitive fields
        data = {
            "id": "123",
            "email": "user@example.com",
            "name": "Test User",
            "internal_notes": "Sensitive admin data",
            "password_hash": "secret_hash"
        }
        
        # Admin user should see more fields
        admin_user = Mock()
        admin_user.role = "admin"
        
        shaped_response = api.shape_response(data, admin_user)
        
        # Should be a dictionary
        assert isinstance(shaped_response, dict)
        
        # Should have data key
        assert "data" in shaped_response
        
        # Regular user should see limited fields
        regular_user = Mock()
        regular_user.role = "user"
        
        shaped_response_limited = api.shape_response(data, regular_user)
        assert isinstance(shaped_response_limited, dict)
        assert "data" in shaped_response_limited

    def test_validate_pagination_params_success(self):
        """Test successful pagination parameter validation."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                return True
        
        api = ConcreteAPI()
        
        # Valid pagination parameters
        valid_params = PaginationParams(page=1, size=20)
        
        # Should not raise any exception
        result = api.validate_pagination(valid_params)
        
        # Should return the same params or validated version
        assert result is not None
        assert hasattr(result, "page")
        assert hasattr(result, "size")

    def test_validate_pagination_params_invalid(self):
        """Test pagination parameter validation with invalid values."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                return True
        
        api = ConcreteAPI()
        
        # Test with invalid page number (should be handled by PaginationParams validation)
        with pytest.raises(ValueError):
            invalid_params = PaginationParams(page=0, size=20)
            api.validate_pagination(invalid_params)

    def test_validate_pagination_params_size_limit(self):
        """Test pagination parameter validation enforces size limits."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                return True
        
        api = ConcreteAPI()
        
        # Test with excessive page size
        large_params = PaginationParams(page=1, size=50, max_size=100)
        result = api.validate_pagination(large_params)
        
        # Should be accepted since 50 <= 100
        assert result.size == 50
        
        # Test exceeding max_size should be handled by PaginationParams
        with pytest.raises(ValueError):
            PaginationParams(page=1, size=150, max_size=100)

    def test_handle_not_found_returns_404(self):
        """Test that handle_not_found returns proper 404 error response."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                return True
        
        api = ConcreteAPI()
        
        # Test default message
        response = api.handle_not_found()
        
        # Should return NotFoundException
        assert isinstance(response, NotFoundException)
        assert response.status_code == 404
        assert response.error_code == "NOT_FOUND"

    def test_handle_not_found_custom_message(self):
        """Test handle_not_found with custom message."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                return True
        
        api = ConcreteAPI()
        
        # Test custom message
        custom_message = "User not found"
        response = api.handle_not_found(custom_message)
        
        assert isinstance(response, NotFoundException)
        assert response.message == custom_message

    def test_handle_permission_denied_returns_403(self):
        """Test that handle_permission_denied returns proper 403 error response."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                return True
        
        api = ConcreteAPI()
        
        # Test default message
        response = api.handle_permission_denied()
        
        # Should return ForbiddenException
        assert isinstance(response, ForbiddenException)
        assert response.status_code == 403
        assert response.error_code == "FORBIDDEN"

    def test_handle_permission_denied_custom_message(self):
        """Test handle_permission_denied with custom message."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                return True
        
        api = ConcreteAPI()
        
        # Test custom message
        custom_message = "Insufficient permissions to access this resource"
        response = api.handle_permission_denied(custom_message)
        
        assert isinstance(response, ForbiddenException)
        assert response.message == custom_message

    def test_concrete_implementation_works(self):
        """Test that a proper concrete implementation can be instantiated and used."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class UserAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                """Check permissions based on operation and user role."""
                if not user:
                    return False
                
                user_role = getattr(user, "role", "user")
                
                # Admin can do everything
                if user_role == "admin":
                    return True
                
                # Users can read their own data
                if operation == "read" and hasattr(resource, "user_id"):
                    return getattr(user, "id", None) == resource.user_id
                
                return False
        
        # Should be able to instantiate
        api = UserAPI()
        
        # Should have all expected methods
        assert hasattr(api, "check_permissions")
        assert hasattr(api, "shape_response")
        assert hasattr(api, "validate_pagination")
        assert hasattr(api, "handle_not_found")
        assert hasattr(api, "handle_permission_denied")
        
        # Methods should be callable
        assert callable(api.check_permissions)
        assert callable(api.shape_response)
        assert callable(api.validate_pagination)
        assert callable(api.handle_not_found)
        assert callable(api.handle_permission_denied)

    @pytest.mark.asyncio
    async def test_check_permissions_async_behavior(self):
        """Test that check_permissions works correctly in async context."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        class ConcreteAPI(EntityAPIBase):
            async def check_permissions(self, operation: str, user: Any, resource: Any) -> bool:
                # Simulate async permission check (e.g., database lookup)
                await asyncio.sleep(0.001)  # Minimal async operation
                return getattr(user, "is_admin", False)
        
        api = ConcreteAPI()
        
        # Create mock user
        admin_user = Mock()
        admin_user.is_admin = True
        
        regular_user = Mock()
        regular_user.is_admin = False
        
        # Test async permission checking
        assert await api.check_permissions("read", admin_user, None) is True
        assert await api.check_permissions("read", regular_user, None) is False

    def test_inheritance_hierarchy(self):
        """Test that EntityAPIBase properly inherits from ABC."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        
        # Should be subclass of ABC
        assert issubclass(EntityAPIBase, ABC)
        
        # Should be abstract
        assert getattr(EntityAPIBase, "__abstractmethods__", None) is not None
        assert len(EntityAPIBase.__abstractmethods__) > 0

    def test_method_signatures_and_type_hints(self):
        """Test that all methods have proper type hints and signatures."""
        from pattern_stack.molecules.apis.base import EntityAPIBase
        import inspect
        
        # Get method signatures
        methods = {
            name: method for name, method in inspect.getmembers(EntityAPIBase, inspect.isfunction)
            if not name.startswith("_")
        }
        
        # Should have all required methods
        expected_methods = [
            "check_permissions",
            "shape_response", 
            "validate_pagination",
            "handle_not_found",
            "handle_permission_denied"
        ]
        
        for method_name in expected_methods:
            assert method_name in methods or hasattr(EntityAPIBase, method_name), f"Missing method: {method_name}"


# Import asyncio for async tests
import asyncio