"""Tests for Pattern Stack core exceptions."""

import pytest

from pattern_stack.core.exceptions import (
    ComponentNotFoundError,
    DomainConflictError,
    InvalidLayerError,
    LoaderError,
    PatternStackError,
    RegistryError,
    ValidationError,
)


class TestPatternStackError:
    """Test base PatternStackError exception."""

    def test_pattern_stack_error(self) -> None:
        """Test PatternStackError is a proper exception."""
        error = PatternStackError("Test error")
        assert str(error) == "Test error"
        assert isinstance(error, Exception)


class TestComponentNotFoundError:
    """Test ComponentNotFoundError exception."""

    def test_component_not_found_with_layer(self) -> None:
        """Test ComponentNotFoundError with layer specified."""
        error = ComponentNotFoundError("test_component", "atoms")
        assert str(error) == "Component 'test_component' not found in layer 'atoms'"
        assert error.component_name == "test_component"
        assert error.layer == "atoms"
        assert isinstance(error, PatternStackError)

    def test_component_not_found_without_layer(self) -> None:
        """Test ComponentNotFoundError without layer."""
        error = ComponentNotFoundError("test_component")
        assert str(error) == "Component 'test_component' not found"
        assert error.component_name == "test_component"
        assert error.layer is None


class TestInvalidLayerError:
    """Test InvalidLayerError exception."""

    def test_invalid_layer_without_valid_layers(self) -> None:
        """Test InvalidLayerError without providing valid layers."""
        error = InvalidLayerError("invalid_layer")
        assert str(error) == "Invalid layer: 'invalid_layer'"
        assert error.layer == "invalid_layer"
        assert error.valid_layers == []
        assert isinstance(error, PatternStackError)

    def test_invalid_layer_with_valid_layers(self) -> None:
        """Test InvalidLayerError with valid layers list."""
        valid_layers = ["atoms", "features", "molecules", "organisms"]
        error = InvalidLayerError("invalid_layer", valid_layers)
        assert str(error) == (
            "Invalid layer: 'invalid_layer'. "
            "Valid layers are: atoms, features, molecules, organisms"
        )
        assert error.layer == "invalid_layer"
        assert error.valid_layers == valid_layers


class TestDomainConflictError:
    """Test DomainConflictError exception."""

    def test_domain_conflict_basic(self) -> None:
        """Test basic DomainConflictError."""
        error = DomainConflictError("test-domain")
        assert str(error) == "Domain conflict in 'test-domain' (registration)"
        assert error.domain_name == "test-domain"
        assert error.conflict_type == "registration"
        assert error.details == ""
        assert isinstance(error, PatternStackError)

    def test_domain_conflict_with_type(self) -> None:
        """Test DomainConflictError with custom conflict type."""
        error = DomainConflictError("test-domain", "dependency")
        assert str(error) == "Domain conflict in 'test-domain' (dependency)"
        assert error.conflict_type == "dependency"

    def test_domain_conflict_with_details(self) -> None:
        """Test DomainConflictError with details."""
        error = DomainConflictError(
            "test-domain",
            "version",
            "Version 2.0.0 conflicts with existing 1.0.0",
        )
        assert str(error) == (
            "Domain conflict in 'test-domain' (version): "
            "Version 2.0.0 conflicts with existing 1.0.0"
        )
        assert error.details == "Version 2.0.0 conflicts with existing 1.0.0"


class TestValidationError:
    """Test ValidationError exception."""

    def test_validation_error_basic(self) -> None:
        """Test basic ValidationError."""
        error = ValidationError("Validation failed")
        assert str(error) == "Validation failed"
        assert error.file_path is None
        assert error.line_number is None
        assert isinstance(error, PatternStackError)

    def test_validation_error_with_file(self) -> None:
        """Test ValidationError with file path."""
        error = ValidationError("Import error", "test/file.py")
        assert str(error) == "test/file.py - Import error"
        assert error.file_path == "test/file.py"
        assert error.line_number is None

    def test_validation_error_with_file_and_line(self) -> None:
        """Test ValidationError with file path and line number."""
        error = ValidationError("Syntax error", "test/file.py", 42)
        assert str(error) == "test/file.py:42 - Syntax error"
        assert error.file_path == "test/file.py"
        assert error.line_number == 42


class TestLoaderError:
    """Test LoaderError exception."""

    def test_loader_error_basic(self) -> None:
        """Test basic LoaderError."""
        error = LoaderError("Failed to load component")
        assert str(error) == "Loader error: Failed to load component"
        assert error.module_path is None
        assert isinstance(error, PatternStackError)

    def test_loader_error_with_module(self) -> None:
        """Test LoaderError with module path."""
        error = LoaderError("Import failed", "pattern_stack.atoms.test")
        assert str(error) == (
            "Loader error in 'pattern_stack.atoms.test': Import failed"
        )
        assert error.module_path == "pattern_stack.atoms.test"


class TestRegistryError:
    """Test RegistryError exception."""

    def test_registry_error_basic(self) -> None:
        """Test basic RegistryError."""
        error = RegistryError("Registration failed")
        assert str(error) == "Registry error: Registration failed"
        assert error.domain is None
        assert isinstance(error, PatternStackError)

    def test_registry_error_with_domain(self) -> None:
        """Test RegistryError with domain."""
        error = RegistryError("Domain not found", "test-domain")
        assert str(error) == "Registry error for domain 'test-domain': Domain not found"
        assert error.domain == "test-domain"


class TestExceptionHierarchy:
    """Test that all exceptions inherit from PatternStackError."""

    def test_all_exceptions_inherit_from_base(self) -> None:
        """Test all custom exceptions inherit from PatternStackError."""
        exceptions = [
            ComponentNotFoundError("test"),
            InvalidLayerError("test"),
            DomainConflictError("test"),
            ValidationError("test"),
            LoaderError("test"),
            RegistryError("test"),
        ]

        for exc in exceptions:
            assert isinstance(exc, PatternStackError)
            assert isinstance(exc, Exception)