"""Tests for Pattern Stack architecture validation."""

import tempfile
import textwrap
from pathlib import Path
from unittest.mock import patch

import pytest

from pattern_stack.testing.architecture.validator import (
    AtomicArchitectureValidator,
    assert_follows_atomic_architecture,
)


class TestAtomicArchitectureValidator:
    """Test suite for AtomicArchitectureValidator class."""

    def test_layer_hierarchy_order(self) -> None:
        """Test that layer hierarchy is correctly ordered."""
        expected_hierarchy = ["atoms", "features", "molecules", "organisms"]
        assert expected_hierarchy == AtomicArchitectureValidator.LAYER_HIERARCHY

    def test_get_layer_from_path_atoms(self) -> None:
        """Test layer identification from atoms path."""
        path = "pattern_stack/atoms/database/models.py"
        result = AtomicArchitectureValidator.get_layer_from_path(path)
        assert result == "atoms"

    def test_get_layer_from_path_features(self) -> None:
        """Test layer identification from features path."""
        path = "pattern_stack/features/users/models.py"
        result = AtomicArchitectureValidator.get_layer_from_path(path)
        assert result == "features"

    def test_get_layer_from_path_molecules(self) -> None:
        """Test layer identification from molecules path."""
        path = "pattern_stack/molecules/auth/services.py"
        result = AtomicArchitectureValidator.get_layer_from_path(path)
        assert result == "molecules"

    def test_get_layer_from_path_organisms(self) -> None:
        """Test layer identification from organisms path."""
        path = "pattern_stack/organisms/api/v1/router.py"
        result = AtomicArchitectureValidator.get_layer_from_path(path)
        assert result == "organisms"

    def test_get_layer_from_path_no_layer(self) -> None:
        """Test layer identification when no layer in path."""
        path = "some/other/path/file.py"
        result = AtomicArchitectureValidator.get_layer_from_path(path)
        assert result is None

    def test_get_layer_from_path_multiple_layers_first_wins(self) -> None:
        """Test that first layer in path is returned when multiple present."""
        path = "pattern_stack/atoms/features/something.py"
        result = AtomicArchitectureValidator.get_layer_from_path(path)
        assert result == "atoms"

    def test_get_layer_from_module_atoms(self) -> None:
        """Test layer identification from atoms module name."""
        module = "pattern_stack.atoms.database.models"
        result = AtomicArchitectureValidator.get_layer_from_module(module)
        assert result == "atoms"

    def test_get_layer_from_module_features(self) -> None:
        """Test layer identification from features module name."""
        module = "pattern_stack.features.users.models"
        result = AtomicArchitectureValidator.get_layer_from_module(module)
        assert result == "features"

    def test_get_layer_from_module_molecules(self) -> None:
        """Test layer identification from molecules module name."""
        module = "pattern_stack.molecules.auth.services"
        result = AtomicArchitectureValidator.get_layer_from_module(module)
        assert result == "molecules"

    def test_get_layer_from_module_organisms(self) -> None:
        """Test layer identification from organisms module name."""
        module = "pattern_stack.organisms.api.v1.router"
        result = AtomicArchitectureValidator.get_layer_from_module(module)
        assert result == "organisms"

    def test_get_layer_from_module_no_layer(self) -> None:
        """Test layer identification when no layer in module name."""
        module = "some.other.module"
        result = AtomicArchitectureValidator.get_layer_from_module(module)
        assert result is None

    def test_get_layer_from_module_external_package(self) -> None:
        """Test layer identification from external package."""
        module = "sqlalchemy.orm"
        result = AtomicArchitectureValidator.get_layer_from_module(module)
        assert result is None

    def test_is_same_feature_same_feature(self) -> None:
        """Test same feature identification for matching features."""
        file_path = "pattern_stack/features/users/models.py"
        module_name = "pattern_stack.features.users.schemas"
        result = AtomicArchitectureValidator.is_same_feature(file_path, module_name)
        assert result is True

    def test_is_same_feature_different_features(self) -> None:
        """Test same feature identification for different features."""
        file_path = "pattern_stack/features/users/models.py"
        module_name = "pattern_stack.features.auth.models"
        result = AtomicArchitectureValidator.is_same_feature(file_path, module_name)
        assert result is False

    def test_is_same_feature_file_not_in_features(self) -> None:
        """Test same feature identification when file not in features."""
        file_path = "pattern_stack/atoms/database/models.py"
        module_name = "pattern_stack.features.users.models"
        result = AtomicArchitectureValidator.is_same_feature(file_path, module_name)
        assert result is False

    def test_is_same_feature_module_not_in_features(self) -> None:
        """Test same feature identification when module not in features."""
        file_path = "pattern_stack/features/users/models.py"
        module_name = "pattern_stack.atoms.database.models"
        result = AtomicArchitectureValidator.is_same_feature(file_path, module_name)
        assert result is False

    def test_is_same_feature_neither_in_features(self) -> None:
        """Test same feature identification when neither is in features."""
        file_path = "pattern_stack/atoms/database/models.py"
        module_name = "pattern_stack.atoms.config.settings"
        result = AtomicArchitectureValidator.is_same_feature(file_path, module_name)
        # When neither path contains 'features', both file_feature and module_feature are None
        # So None == None returns True, which is the current behavior
        assert result is True


class TestValidateImports:
    """Test suite for import validation functionality."""

    def test_validate_imports_valid_atoms_file(self) -> None:
        """Test validation of valid atoms layer file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create atoms file with valid imports
            file_content = textwrap.dedent('''
                """Valid atoms layer file."""
                import os
                from typing import Optional
                from sqlalchemy import Column
                # No pattern_stack imports to other layers
            ''')
            f.write(file_content)
            f.flush()

            # Mock the path to appear as atoms layer
            with patch.object(
                Path,
                "parts",
                new_callable=lambda: ["pattern_stack", "atoms", "database.py"],
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert violations == []

    def test_validate_imports_atoms_importing_features_violation(self) -> None:
        """Test validation detects atoms importing from features."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create atoms file importing from features
            file_content = textwrap.dedent('''
                """Invalid atoms layer file."""
                from pattern_stack.features.users.models import User
                from pattern_stack.atoms.database import Base
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with patch.object(
                AtomicArchitectureValidator, "get_layer_from_path", return_value="atoms"
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert len(violations) == 1
        assert "atoms" in violations[0]
        assert "features" in violations[0]
        assert "pattern_stack.features.users.models" in violations[0]

    def test_validate_imports_features_importing_molecules_violation(self) -> None:
        """Test validation detects features importing from molecules."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create features file importing from molecules
            file_content = textwrap.dedent('''
                """Invalid features layer file."""
                from pattern_stack.molecules.auth.services import AuthService
                from pattern_stack.atoms.database import Base
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'features'
            with patch.object(
                AtomicArchitectureValidator,
                "get_layer_from_path",
                return_value="features",
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert len(violations) == 1
        assert "features" in violations[0]
        assert "molecules" in violations[0]
        assert "pattern_stack.molecules.auth.services" in violations[0]

    def test_validate_imports_cross_feature_violation(self) -> None:
        """Test validation detects cross-feature imports."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create features file importing from different feature
            file_content = textwrap.dedent('''
                """Invalid features layer file with cross-feature import."""
                from pattern_stack.features.auth.models import AuthModel
                from pattern_stack.atoms.database import Base
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'features' and is_same_feature to return False
            with (
                patch.object(
                    AtomicArchitectureValidator,
                    "get_layer_from_path",
                    return_value="features",
                ),
                patch.object(
                    AtomicArchitectureValidator, "is_same_feature", return_value=False
                ),
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert len(violations) == 1
        assert "Cross-feature import detected" in violations[0]
        assert "pattern_stack.features.auth.models" in violations[0]

    def test_validate_imports_valid_feature_same_feature_import(self) -> None:
        """Test validation allows same-feature imports."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create features file importing from same feature
            file_content = textwrap.dedent('''
                """Valid features layer file with same-feature import."""
                from pattern_stack.features.users.schemas import UserSchema
                from pattern_stack.atoms.database import Base
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'features' and is_same_feature to return True
            with (
                patch.object(
                    AtomicArchitectureValidator,
                    "get_layer_from_path",
                    return_value="features",
                ),
                patch.object(
                    AtomicArchitectureValidator, "is_same_feature", return_value=True
                ),
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert violations == []

    def test_validate_imports_valid_organisms_importing_all_lower_layers(self) -> None:
        """Test validation allows organisms to import from all lower layers."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create organisms file importing from all lower layers
            file_content = textwrap.dedent('''
                """Valid organisms layer file."""
                from pattern_stack.atoms.database import Base
                from pattern_stack.features.users.models import User
                from pattern_stack.molecules.auth.services import AuthService
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'organisms'
            with patch.object(
                AtomicArchitectureValidator,
                "get_layer_from_path",
                return_value="organisms",
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert violations == []

    def test_validate_imports_file_outside_layer_hierarchy(self) -> None:
        """Test validation for files outside layer hierarchy."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create file outside layer hierarchy
            file_content = textwrap.dedent('''
                """File outside layer hierarchy."""
                from pattern_stack.features.users.models import User
                from pattern_stack.organisms.api.router import Router
            ''')
            f.write(file_content)
            f.flush()

            # Use actual file path (no layer in it)
            violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        # Files outside hierarchy should not be validated
        assert violations == []

    def test_validate_imports_external_imports_allowed(self) -> None:
        """Test that external imports are always allowed."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create atoms file with external imports
            file_content = textwrap.dedent('''
                """Atoms layer file with external imports."""
                import os
                import sys
                from typing import Optional, List
                from sqlalchemy import Column, Integer
                from fastapi import FastAPI
                from pydantic import BaseModel
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with patch.object(
                AtomicArchitectureValidator, "get_layer_from_path", return_value="atoms"
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert violations == []

    def test_validate_imports_multiple_violations(self) -> None:
        """Test validation detects multiple violations in one file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create atoms file with multiple violations
            file_content = textwrap.dedent('''
                """Invalid atoms layer file with multiple violations."""
                from pattern_stack.features.users.models import User
                from pattern_stack.molecules.auth.services import AuthService
                from pattern_stack.organisms.api.router import Router
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with patch.object(
                AtomicArchitectureValidator, "get_layer_from_path", return_value="atoms"
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert len(violations) == 3
        assert any("features" in v for v in violations)
        assert any("molecules" in v for v in violations)
        assert any("organisms" in v for v in violations)

    def test_validate_imports_import_from_vs_import_statements(self) -> None:
        """Test validation works with both import types."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create atoms file with both import statement types
            file_content = textwrap.dedent('''
                """Invalid atoms layer file with different import types."""
                import pattern_stack.features.users.models
                from pattern_stack.molecules.auth import services
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with patch.object(
                AtomicArchitectureValidator, "get_layer_from_path", return_value="atoms"
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert len(violations) == 2
        assert any("pattern_stack.features.users.models" in v for v in violations)
        assert any("pattern_stack.molecules.auth" in v for v in violations)


class TestAssertFollowsAtomicArchitecture:
    """Test suite for assert_follows_atomic_architecture helper function."""

    def test_assert_follows_atomic_architecture_valid_file(self) -> None:
        """Test assertion passes for valid architecture."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create valid atoms file
            file_content = textwrap.dedent('''
                """Valid atoms layer file."""
                import os
                from sqlalchemy import Column
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with patch.object(
                AtomicArchitectureValidator, "get_layer_from_path", return_value="atoms"
            ):
                # Should not raise
                assert_follows_atomic_architecture(f.name)

            Path(f.name).unlink()  # Clean up

    def test_assert_follows_atomic_architecture_invalid_file(self) -> None:
        """Test assertion fails for invalid architecture."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create invalid atoms file
            file_content = textwrap.dedent('''
                """Invalid atoms layer file."""
                from pattern_stack.features.users.models import User
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with (
                patch.object(
                    AtomicArchitectureValidator,
                    "get_layer_from_path",
                    return_value="atoms",
                ),
                pytest.raises(AssertionError) as exc_info,
            ):
                assert_follows_atomic_architecture(f.name)

            Path(f.name).unlink()  # Clean up

        error_message = str(exc_info.value)
        assert "Atomic architecture violations found:" in error_message
        assert "atoms" in error_message
        assert "features" in error_message

    def test_assert_follows_atomic_architecture_multiple_violations(self) -> None:
        """Test assertion provides detailed error for multiple violations."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create invalid atoms file with multiple violations
            file_content = textwrap.dedent('''
                """Invalid atoms layer file with multiple violations."""
                from pattern_stack.features.users.models import User
                from pattern_stack.molecules.auth.services import AuthService
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with (
                patch.object(
                    AtomicArchitectureValidator,
                    "get_layer_from_path",
                    return_value="atoms",
                ),
                pytest.raises(AssertionError) as exc_info,
            ):
                assert_follows_atomic_architecture(f.name)

            Path(f.name).unlink()  # Clean up

        error_message = str(exc_info.value)
        assert "Atomic architecture violations found:" in error_message
        assert error_message.count("pattern_stack.features") >= 1
        assert error_message.count("pattern_stack.molecules") >= 1

    def test_assert_follows_atomic_architecture_file_outside_hierarchy(self) -> None:
        """Test assertion passes for files outside layer hierarchy."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create file outside layer hierarchy
            file_content = textwrap.dedent('''
                """File outside layer hierarchy."""
                from pattern_stack.features.users.models import User
            ''')
            f.write(file_content)
            f.flush()

            # Use actual file path (no layer in it)
            # Should not raise because file is outside hierarchy
            assert_follows_atomic_architecture(f.name)

            Path(f.name).unlink()  # Clean up


class TestEdgeCases:
    """Test suite for edge cases and error conditions."""

    def test_validate_imports_empty_file(self) -> None:
        """Test validation of empty file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Empty file
            f.write("")
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with patch.object(
                AtomicArchitectureValidator, "get_layer_from_path", return_value="atoms"
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        assert violations == []

    def test_validate_imports_syntax_error_file(self) -> None:
        """Test validation handles syntax errors gracefully."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # File with syntax error
            file_content = "import invalid syntax here\nfrom"
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with patch.object(
                AtomicArchitectureValidator,
                "get_layer_from_path",
                return_value="atoms",
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)
                # Should return syntax error as violation message instead of raising
                assert len(violations) == 1
                assert "Syntax error" in violations[0]
                assert f.name in violations[0]

            Path(f.name).unlink()  # Clean up

    def test_validate_imports_relative_imports(self) -> None:
        """Test validation with relative imports."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # File with relative imports
            file_content = textwrap.dedent('''
                """File with relative imports."""
                from . import models
                from ..auth import services
                from ...atoms.database import Base
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'features'
            with patch.object(
                AtomicArchitectureValidator,
                "get_layer_from_path",
                return_value="features",
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        # Relative imports should be ignored (no module name)
        assert violations == []

    def test_validate_imports_import_from_none_module(self) -> None:
        """Test validation with import from None module."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # File with import from None (relative import)
            file_content = textwrap.dedent('''
                """File with relative import from None."""
                from . import something
            ''')
            f.write(file_content)
            f.flush()

            # Mock get_layer_from_path to return 'atoms'
            with patch.object(
                AtomicArchitectureValidator, "get_layer_from_path", return_value="atoms"
            ):
                violations = AtomicArchitectureValidator.validate_imports(f.name)

            Path(f.name).unlink()  # Clean up

        # Should handle None module gracefully
        assert violations == []

    def test_get_layer_from_path_windows_paths(self) -> None:
        """Test layer identification with Windows-style paths."""
        # Test with Path object to handle both Unix and Windows separators
        path = Path("pattern_stack") / "atoms" / "database" / "models.py"
        result = AtomicArchitectureValidator.get_layer_from_path(str(path))
        assert result == "atoms"

    def test_get_layer_from_path_deep_nesting(self) -> None:
        """Test layer identification with deeply nested paths."""
        path = "some/very/deep/pattern_stack/features/users/subdirectory/models.py"
        result = AtomicArchitectureValidator.get_layer_from_path(path)
        assert result == "features"

    def test_is_same_feature_edge_cases(self) -> None:
        """Test same feature identification edge cases."""
        # File with features but no feature name
        file_path = "pattern_stack/features/"
        module_name = "pattern_stack.features.users.models"
        result = AtomicArchitectureValidator.is_same_feature(file_path, module_name)
        assert result is False

        # Module with features but no feature name
        file_path = "pattern_stack/features/users/models.py"
        module_name = "pattern_stack.features"
        result = AtomicArchitectureValidator.is_same_feature(file_path, module_name)
        assert result is False

    def test_validate_imports_file_not_found(self) -> None:
        """Test validation handles file not found errors gracefully."""
        nonexistent_file = "/path/to/nonexistent/file.py"

        # Mock get_layer_from_path to return 'atoms'
        with patch.object(
            AtomicArchitectureValidator,
            "get_layer_from_path",
            return_value="atoms",
        ):
            violations = AtomicArchitectureValidator.validate_imports(nonexistent_file)
            # Should return file not found error as violation message
            assert len(violations) == 1
            assert "File not found" in violations[0]
            assert nonexistent_file in violations[0]
