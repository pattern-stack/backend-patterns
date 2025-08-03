"""Atomic Architecture validator for Pattern Stack applications.

This module provides validation tools to ensure code follows Atomic Architecture
principles and maintains proper layer separation.
"""

import ast
from pathlib import Path
from typing import ClassVar


class AtomicArchitectureValidator:
    """Validator class for Atomic Architecture rules in Pattern Stack applications.

    This validator ensures that:
    - Lower layers don't import from higher layers
    - Features don't cross-import from other features
    - Import dependencies follow the established hierarchy

    Layer Hierarchy (lowest to highest):
    1. atoms - Core infrastructure and utilities
    2. features - Domain models and data services
    3. molecules - Business logic orchestration
    4. organisms - HTTP/API layer and external interfaces
    """

    LAYER_HIERARCHY: ClassVar[list[str]] = [
        "atoms",
        "features",
        "molecules",
        "organisms",
    ]

    @classmethod
    def get_layer_from_path(cls, file_path: str) -> str | None:
        """Extract the layer name from a file path.

        Args:
            file_path: Path to the source file

        Returns:
            The layer name if found, None otherwise
        """
        path_parts = Path(file_path).parts

        for part in path_parts:
            if part in cls.LAYER_HIERARCHY:
                return part

        return None

    @classmethod
    def validate_imports(cls, file_path: str) -> list[str]:
        """Validate that a file follows atomic architecture import rules.

        Args:
            file_path: Path to the source file to validate

        Returns:
            List of violation messages (empty if valid)
        """
        violations: list[str] = []

        layer = cls.get_layer_from_path(file_path)
        if not layer:
            return violations

        layer_index = cls.LAYER_HIERARCHY.index(layer)

        try:
            with open(file_path) as f:
                content = f.read()
            tree = ast.parse(content, filename=file_path)
        except FileNotFoundError:
            violations.append(f"File not found: {file_path}")
            return violations
        except PermissionError:
            violations.append(f"Permission denied reading file: {file_path}")
            return violations
        except UnicodeDecodeError as e:
            violations.append(f"Unable to decode file {file_path}: {e}")
            return violations
        except SyntaxError as e:
            violations.append(f"Syntax error in {file_path}: {e}")
            return violations
        except Exception as e:
            violations.append(f"Error parsing {file_path}: {e}")
            return violations

        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module_name = None

                if isinstance(node, ast.Import):
                    for alias in node.names:
                        module_name = alias.name
                elif isinstance(node, ast.ImportFrom) and node.module:
                    module_name = node.module

                if module_name and module_name.startswith("pattern_stack."):
                    imported_layer = cls.get_layer_from_module(module_name)

                    if imported_layer:
                        imported_index = cls.LAYER_HIERARCHY.index(imported_layer)

                        # Check if importing from a higher layer
                        if imported_index > layer_index:
                            violations.append(
                                f"Layer '{layer}' cannot import from higher layer '{imported_layer}': {module_name}"
                            )

                        # Check cross-feature imports
                        if (
                            layer == "features"
                            and imported_layer == "features"
                            and not cls.is_same_feature(file_path, module_name)
                        ):
                            violations.append(
                                f"Cross-feature import detected: {module_name}"
                            )

        return violations

    @classmethod
    def get_layer_from_module(cls, module_name: str) -> str | None:
        """Extract layer from module name.

        Args:
            module_name: Python module name (e.g., "pattern_stack.atoms.database")

        Returns:
            The layer name if found, None otherwise
        """
        parts = module_name.split(".")

        for part in parts:
            if part in cls.LAYER_HIERARCHY:
                return part

        return None

    @classmethod
    def is_same_feature(cls, file_path: str, module_name: str) -> bool:
        """Check if file and imported module are from the same feature.

        Args:
            file_path: Path to the source file
            module_name: Name of the imported module

        Returns:
            True if both are from the same feature, False otherwise
        """
        file_parts = Path(file_path).parts
        module_parts = module_name.split(".")

        # Extract feature names
        file_feature = None
        module_feature = None

        for i, part in enumerate(file_parts):
            if part == "features" and i + 1 < len(file_parts):
                file_feature = file_parts[i + 1]
                break

        for i, part in enumerate(module_parts):
            if part == "features" and i + 1 < len(module_parts):
                module_feature = module_parts[i + 1]
                break

        return file_feature == module_feature


def assert_follows_atomic_architecture(file_path: str) -> None:
    """Assert that a file follows atomic architecture rules.

    This is the main function used in tests to validate architecture compliance.

    Args:
        file_path: Path to the source file to validate

    Raises:
        AssertionError: If any architecture violations are found

    Example:
        def test_user_model_architecture():
            assert_follows_atomic_architecture("pattern_stack/features/users/models.py")
    """
    violations = AtomicArchitectureValidator.validate_imports(file_path)

    if violations:
        raise AssertionError(
            "Atomic architecture violations found:\n" + "\n".join(violations)
        )
