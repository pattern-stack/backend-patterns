"""Test suite for custom exception classes.

Following TDD approach - writing tests first for HOOP-81.
"""

from pattern_stack.atoms.exceptions import (
    BaseAppError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    PermissionError,
    ValidationError,
)


class TestBaseAppError:
    """Test cases for BaseAppError."""

    def test_base_exception_with_message(self):
        """Test creating base exception with message."""
        exc = BaseAppError("Test error message")
        assert str(exc) == "Test error message"
        assert exc.message == "Test error message"
        assert exc.error_code == "APP_ERROR"
        assert exc.status_code == 500
        assert exc.details is None

    def test_base_exception_with_details(self):
        """Test creating base exception with details."""
        details = {"field": "username", "issue": "already exists"}
        exc = BaseAppError("Error occurred", details=details)
        assert exc.message == "Error occurred"
        assert exc.details == details
        assert exc.error_code == "APP_ERROR"
        assert exc.status_code == 500

    def test_base_exception_with_custom_error_code(self):
        """Test creating base exception with custom error code."""
        exc = BaseAppError("Error", error_code="CUSTOM_CODE")
        assert exc.error_code == "CUSTOM_CODE"

    def test_base_exception_with_custom_status_code(self):
        """Test creating base exception with custom status code."""
        exc = BaseAppError("Error", status_code=400)
        assert exc.status_code == 400

    def test_base_exception_serialization(self):
        """Test exception can be serialized to dict."""
        details = {"field": "email", "value": "invalid"}
        exc = BaseAppError(
            "Validation failed",
            error_code="VALIDATION_ERROR",
            status_code=422,
            details=details,
        )

        serialized = exc.to_dict()
        assert serialized == {
            "error_code": "VALIDATION_ERROR",
            "message": "Validation failed",
            "details": details,
            "status_code": 422,
        }


class TestNotFoundError:
    """Test cases for NotFoundError."""

    def test_not_found_defaults(self):
        """Test NotFoundError with default values."""
        exc = NotFoundError("User not found")
        assert exc.message == "User not found"
        assert exc.error_code == "NOT_FOUND"
        assert exc.status_code == 404

    def test_not_found_with_resource_type(self):
        """Test NotFoundError with resource type."""
        exc = NotFoundError("Player", resource_type="Player", resource_id="123")
        assert exc.message == "Player not found"
        assert exc.error_code == "NOT_FOUND"
        assert exc.status_code == 404
        assert exc.details == {"resource_type": "Player", "resource_id": "123"}

    def test_not_found_with_details(self):
        """Test NotFoundError with additional details."""
        exc = NotFoundError(
            "Team not found", details={"team_id": "456", "league": "NBA"}
        )
        assert exc.details == {"team_id": "456", "league": "NBA"}


class TestPermissionError:
    """Test cases for PermissionError."""

    def test_permission_error_defaults(self):
        """Test PermissionError with default values."""
        exc = PermissionError("Access denied")
        assert exc.message == "Access denied"
        assert exc.error_code == "PERMISSION_DENIED"
        assert exc.status_code == 403

    def test_permission_error_with_action(self):
        """Test PermissionError with action details."""
        exc = PermissionError(
            "Cannot delete team",
            action="delete",
            resource="team",
            required_permission="team:delete",
        )
        assert exc.message == "Cannot delete team"
        assert exc.details == {
            "action": "delete",
            "resource": "team",
            "required_permission": "team:delete",
        }


class TestValidationError:
    """Test cases for ValidationError."""

    def test_validation_error_defaults(self):
        """Test ValidationError with default values."""
        exc = ValidationError("Invalid input")
        assert exc.message == "Invalid input"
        assert exc.error_code == "VALIDATION_ERROR"
        assert exc.status_code == 422

    def test_validation_error_with_field_errors(self):
        """Test ValidationError with field errors."""
        field_errors = {
            "email": ["Invalid email format"],
            "age": ["Must be greater than 0"],
        }
        exc = ValidationError("Validation failed", field_errors=field_errors)
        assert exc.details == {"field_errors": field_errors}

    def test_validation_error_with_single_field(self):
        """Test ValidationError for single field."""
        exc = ValidationError(
            "Invalid email",
            field="email",
            value="not-an-email",
            constraint="email_format",
        )
        assert exc.details == {
            "field": "email",
            "value": "not-an-email",
            "constraint": "email_format",
        }


class TestBusinessRuleError:
    """Test cases for BusinessRuleError."""

    def test_business_rule_defaults(self):
        """Test BusinessRuleError with default values."""
        exc = BusinessRuleError("Business rule violated")
        assert exc.message == "Business rule violated"
        assert exc.error_code == "BUSINESS_RULE_ERROR"
        assert exc.status_code == 400

    def test_business_rule_with_rule_details(self):
        """Test BusinessRuleError with rule details."""
        exc = BusinessRuleError(
            "Cannot exceed salary cap",
            rule="salary_cap",
            current_value=100000,
            limit=95000,
        )
        assert exc.details == {
            "rule": "salary_cap",
            "current_value": 100000,
            "limit": 95000,
        }


class TestConflictError:
    """Test cases for ConflictError."""

    def test_conflict_error_defaults(self):
        """Test ConflictError with default values."""
        exc = ConflictError("Resource conflict")
        assert exc.message == "Resource conflict"
        assert exc.error_code == "CONFLICT"
        assert exc.status_code == 409

    def test_conflict_error_with_conflicting_resource(self):
        """Test ConflictError with conflicting resource details."""
        exc = ConflictError(
            "Username already exists",
            resource_type="User",
            conflicting_field="username",
            conflicting_value="john_doe",
        )
        assert exc.details == {
            "resource_type": "User",
            "conflicting_field": "username",
            "conflicting_value": "john_doe",
        }

    def test_conflict_error_with_existing_id(self):
        """Test ConflictError with existing resource ID."""
        exc = ConflictError(
            "Player already on team",
            existing_id="player-123",
            attempted_action="add_to_team",
        )
        assert exc.details == {
            "existing_id": "player-123",
            "attempted_action": "add_to_team",
        }


class TestExceptionInheritance:
    """Test exception inheritance and isinstance checks."""

    def test_all_exceptions_inherit_from_base(self):
        """Test all custom exceptions inherit from BaseAppError."""
        exceptions = [
            NotFoundError("test"),
            PermissionError("test"),
            ValidationError("test"),
            BusinessRuleError("test"),
            ConflictError("test"),
        ]

        for exc in exceptions:
            assert isinstance(exc, BaseAppError)
            assert isinstance(exc, Exception)

    def test_exception_types_are_distinct(self):
        """Test each exception type is distinct."""
        not_found = NotFoundError("test")
        permission = PermissionError("test")
        ValidationError("test")  # verify instance creation
        BusinessRuleError("test")  # verify instance creation
        ConflictError("test")  # verify instance creation

        # Each should only be instance of its own type
        assert isinstance(not_found, NotFoundError)
        assert not isinstance(not_found, PermissionError)
        assert not isinstance(not_found, ValidationError)

        assert isinstance(permission, PermissionError)
        assert not isinstance(permission, NotFoundError)
        assert not isinstance(permission, ConflictError)
