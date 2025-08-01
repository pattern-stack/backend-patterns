"""Tests for architecture validation in the users feature."""

import ast
from pathlib import Path

import pytest

from tests.utils import AtomicArchitectureValidator, assert_follows_atomic_architecture


class TestUsersArchitecture:
    """Test architecture rules for the users feature."""

    @pytest.mark.unit
    def test_users_models_follow_atomic_architecture(self):
        """Test that users models follow atomic architecture rules."""
        models_path = Path("app/features/users/models.py")

        if models_path.exists():
            assert_follows_atomic_architecture(str(models_path))

    @pytest.mark.unit
    def test_users_models_only_import_from_atoms(self):
        """Test that user models only import from atoms layer."""
        models_path = Path("app/features/users/models.py")

        if not models_path.exists():
            pytest.skip("User models file does not exist")

        violations = AtomicArchitectureValidator.validate_imports(str(models_path))

        # Should have no violations
        assert len(violations) == 0, f"Architecture violations found: {violations}"

    @pytest.mark.unit
    def test_user_model_has_no_business_logic_methods(self):
        """Test that User model contains only data definition, no business logic."""
        models_path = Path("app/features/users/models.py")

        if not models_path.exists():
            pytest.skip("User models file does not exist")

        with open(models_path) as f:
            tree = ast.parse(f.read())

        # Find the User class
        user_class = None
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == "User":
                user_class = node
                break

        if user_class is None:
            pytest.skip("User class not found in models file")

        # Check for business logic methods (anything beyond basic getters/setters/properties)
        business_logic_indicators = [
            "calculate",
            "process",
            "validate",
            "send",
            "create",
            "update",
            "delete",
            "authenticate",
            "authorize",
            "check",
            "verify",
            "transform",
            "convert",
        ]

        for node in user_class.body:
            if isinstance(node, ast.FunctionDef):
                method_name = node.name.lower()

                # Skip magic methods and properties
                if method_name.startswith("__") and method_name.endswith("__"):
                    continue

                # Check if method name suggests business logic
                for indicator in business_logic_indicators:
                    if indicator in method_name:
                        pytest.fail(
                            f"User model contains business logic method '{node.name}'. "
                            f"Business logic should be in service layer, not models."
                        )

    @pytest.mark.unit
    def test_user_model_only_contains_data_fields(self):
        """Test that User model primarily contains data field definitions."""
        models_path = Path("app/features/users/models.py")

        if not models_path.exists():
            pytest.skip("User models file does not exist")

        with open(models_path) as f:
            tree = ast.parse(f.read())

        # Find the User class
        user_class = None
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == "User":
                user_class = node
                break

        if user_class is None:
            pytest.skip("User class not found in models file")

        # Count assignments (field definitions) vs methods
        assignments = 0
        methods = 0

        for node in user_class.body:
            if isinstance(node, ast.Assign):
                assignments += 1
            elif isinstance(node, ast.FunctionDef) and not (
                node.name.startswith("__") and node.name.endswith("__")
            ):
                # Skip magic methods
                methods += 1

        # Models should be primarily data definitions
        # Allow some methods, but assignments should dominate
        if assignments == 0:
            pytest.fail("User model has no field assignments - this seems wrong")

        if methods > assignments:
            pytest.fail(
                f"User model has more methods ({methods}) than field assignments ({assignments}). "
                f"Models should be primarily data definitions."
            )

    @pytest.mark.unit
    def test_user_model_imports_are_minimal(self):
        """Test that User model has minimal imports (only what's needed)."""
        models_path = Path("app/features/users/models.py")

        if not models_path.exists():
            pytest.skip("User models file does not exist")

        with open(models_path) as f:
            tree = ast.parse(f.read())

        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)

        # Models should only import database-related modules
        allowed_patterns = [
            "sqlalchemy",
            "datetime",
            "app.atoms.database",
            "app.atoms.mixins",
            "typing",
            "enum",
        ]

        for import_name in imports:
            allowed = False
            for pattern in allowed_patterns:
                if pattern in import_name:
                    allowed = True
                    break

            if not allowed:
                pytest.fail(
                    f"User model imports '{import_name}' which may indicate business logic. "
                    f"Models should only import database and typing modules."
                )

    @pytest.mark.unit
    def test_users_factories_follow_architecture(self):
        """Test that user factories follow architecture rules."""
        factory_path = Path("tests/features/users/factories.py")

        if factory_path.exists():
            assert_follows_atomic_architecture(str(factory_path))

    @pytest.mark.unit
    def test_users_test_files_follow_architecture(self):
        """Test that user test files follow architecture rules."""
        test_files = [
            Path("tests/features/users/test_models.py"),
            Path("tests/features/users/factories.py"),
        ]

        for test_file in test_files:
            if test_file.exists():
                assert_follows_atomic_architecture(str(test_file))

    @pytest.mark.unit
    def test_no_cross_feature_imports_in_users(self):
        """Test that users feature doesn't import from other features."""
        users_dir = Path("app/features/users")

        if not users_dir.exists():
            pytest.skip("Users feature directory does not exist")

        for py_file in users_dir.glob("*.py"):
            if py_file.name == "__init__.py":
                continue

            violations = AtomicArchitectureValidator.validate_imports(str(py_file))

            # Filter for cross-feature import violations
            cross_feature_violations = [
                v for v in violations if "Cross-feature import detected" in v
            ]

            assert len(cross_feature_violations) == 0, (
                f"Cross-feature imports found in {py_file}: {cross_feature_violations}"
            )

    @pytest.mark.unit
    def test_atomic_architecture_validator_works_with_real_files(self):
        """Test that the architecture validator correctly processes real files."""
        models_path = Path("app/features/users/models.py")

        if not models_path.exists():
            pytest.skip("User models file does not exist")

        # Test layer detection
        layer = AtomicArchitectureValidator.get_layer_from_path(str(models_path))
        assert layer == "features"

        # Test import validation doesn't crash
        violations = AtomicArchitectureValidator.validate_imports(str(models_path))
        assert isinstance(violations, list)

    @pytest.mark.unit
    def test_users_feature_structure_follows_conventions(self):
        """Test that users feature follows expected directory structure."""
        users_dir = Path("app/features/users")

        if not users_dir.exists():
            pytest.skip("Users feature directory does not exist")

        # Check for expected files
        expected_files = ["__init__.py", "models.py"]

        existing_files = [f.name for f in users_dir.glob("*.py")]

        for expected_file in expected_files:
            if expected_file not in existing_files:
                pytest.fail(
                    f"Expected file '{expected_file}' not found in users feature"
                )

    @pytest.mark.unit
    def test_imports_within_same_feature_are_allowed(self):
        """Test that imports within the same feature are allowed."""
        # This test validates the architecture rules allow same-feature imports
        # Test file content would contain imports like:
        # from pattern_stack.features.users.models import User
        # from pattern_stack.features.users.schemas import UserSchema
        # A test file path would be like: "app/features/users/test_file.py"

        # Simulate the validation without actually creating the file
        # by testing the same-feature logic directly
        assert (
            AtomicArchitectureValidator.is_same_feature(
                "app/features/users/service.py", "app.features.users.models"
            )
            is True
        )

        assert (
            AtomicArchitectureValidator.is_same_feature(
                "app/features/users/service.py", "app.features.leagues.models"
            )
            is False
        )

    @pytest.mark.unit
    def test_layer_hierarchy_is_enforced(self):
        """Test that layer hierarchy prevents upward imports."""
        # Test that features can't import from molecules
        hierarchy = AtomicArchitectureValidator.LAYER_HIERARCHY
        features_index = hierarchy.index("features")
        molecules_index = hierarchy.index("molecules")

        assert features_index < molecules_index, (
            "Features should be lower than molecules"
        )

        # Test actual violation detection would work
        # (We test this conceptually since we don't have molecules layer files yet)
        atoms_index = hierarchy.index("atoms")
        assert atoms_index < features_index, "Atoms should be lower than features"

    @pytest.mark.unit
    def test_architecture_validation_catches_violations(self):
        """Test that architecture validation would catch violations in real code."""
        # This test ensures our validation logic is working
        # by testing the underlying validation functions

        # Test that get_layer_from_module works correctly
        assert (
            AtomicArchitectureValidator.get_layer_from_module("app.atoms.database")
            == "atoms"
        )
        assert (
            AtomicArchitectureValidator.get_layer_from_module(
                "app.features.users.models"
            )
            == "features"
        )
        assert (
            AtomicArchitectureValidator.get_layer_from_module("app.molecules.auth")
            == "molecules"
        )

        # Test that get_layer_from_path works correctly
        assert (
            AtomicArchitectureValidator.get_layer_from_path(
                "app/features/users/models.py"
            )
            == "features"
        )
        assert (
            AtomicArchitectureValidator.get_layer_from_path("app/atoms/database.py")
            == "atoms"
        )
