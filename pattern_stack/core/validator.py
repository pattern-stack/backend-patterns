"""Architecture validator for Pattern Stack applications.

This module provides validation tools to ensure code follows Atomic Architecture
principles and maintains proper layer separation.
"""

import ast
import re
import time
from pathlib import Path
from typing import Any, ClassVar

from pattern_stack.core.types import LayerType, ValidationResult


class ArchitectureValidator:
    """Validator for Atomic Architecture rules in Pattern Stack applications.

    This validator ensures that:
    - Lower layers don't import from higher layers
    - Features don't cross-import from other features
    - Import dependencies follow the established hierarchy
    - Naming conventions are followed
    - Layer boundaries are maintained
    """

    LAYER_HIERARCHY: ClassVar[list[str]] = [
        LayerType.ATOMS.value,
        LayerType.FEATURES.value,
        LayerType.MOLECULES.value,
        LayerType.ORGANISMS.value,
    ]

    # Naming convention patterns
    NAMING_PATTERNS: ClassVar[dict[str, re.Pattern[str]]] = {
        "service": re.compile(r"^[A-Z][a-zA-Z]*Service$"),
        "model": re.compile(r"^[A-Z][a-zA-Z]*$"),
        "schema": re.compile(
            r"^[A-Z][a-zA-Z]*(Create|Update|Response|Filter|InDB|Base)?$"
        ),
        "api": re.compile(r"^[A-Z][a-zA-Z]*API$"),
        "workflow": re.compile(r"^[A-Z][a-zA-Z]*Workflow$"),
    }

    def __init__(self) -> None:
        """Initialize the validator."""
        self._cache: dict[str, Any] = {}

    def validate_project(
        self,
        project_root: Path,
        include_warnings: bool = True,
        check_naming: bool = True,
    ) -> ValidationResult:
        """Validate an entire project's architecture.

        Args:
            project_root: Root directory of the project
            include_warnings: Whether to include warnings in validation
            check_naming: Whether to check naming conventions

        Returns:
            ValidationResult with details of any violations found
        """
        start_time = time.time()
        result = ValidationResult(is_valid=True)

        # Find all Python files in the project
        pattern_stack_dir = project_root / "pattern_stack"
        if not pattern_stack_dir.exists():
            result.add_error(
                f"pattern_stack directory not found at {pattern_stack_dir}"
            )
            return result

        for py_file in pattern_stack_dir.rglob("*.py"):
            # Skip certain directories
            if any(
                part in str(py_file)
                for part in [
                    "__pycache__",
                    "migrations",
                    "__tests__",
                    ".git",
                    "mypy_plugin",
                ]
            ):
                continue

            file_result = self.validate_file(
                py_file,
                include_warnings=include_warnings,
                check_naming=check_naming,
            )
            result.merge(file_result)

        result.validation_time = time.time() - start_time
        return result

    def validate_file(
        self,
        file_path: Path,
        include_warnings: bool = True,
        check_naming: bool = True,
    ) -> ValidationResult:
        """Validate a single file's architecture compliance.

        Args:
            file_path: Path to the file to validate
            include_warnings: Whether to include warnings
            check_naming: Whether to check naming conventions

        Returns:
            ValidationResult for this file
        """
        result = ValidationResult(is_valid=True, file_count=1)
        result.files_validated.append(file_path)

        # Validate imports
        import_violations = self._validate_imports(file_path)
        for violation in import_violations:
            result.add_error(violation)

        # Validate naming conventions if requested
        if check_naming:
            naming_violations = self._validate_naming(file_path)
            for violation in naming_violations:
                if include_warnings:
                    result.add_warning(violation)

        # Validate layer structure
        structure_violations = self._validate_layer_structure(file_path)
        for violation in structure_violations:
            result.add_error(violation)

        return result

    def _validate_imports(self, file_path: Path | str) -> list[str]:
        """Validate import rules for a file.

        Args:
            file_path: Path to the file to validate

        Returns:
            List of violation messages
        """
        violations: list[str] = []
        file_path = Path(file_path) if isinstance(file_path, str) else file_path

        layer = self._get_layer_from_path(str(file_path))
        if not layer:
            return violations

        layer_type = LayerType(layer)

        try:
            with open(file_path, encoding="utf-8") as f:
                content = f.read()
            tree = ast.parse(content, filename=str(file_path))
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
                module_name = self._get_module_name(node)
                if module_name and module_name.startswith("pattern_stack."):
                    imported_layer = self._get_layer_from_module(module_name)
                    if imported_layer:
                        imported_layer_type = LayerType(imported_layer)

                        # Check layer hierarchy
                        if not layer_type.can_import_from(imported_layer_type):
                            violations.append(
                                f"Layer '{layer}' cannot import from higher layer "
                                f"'{imported_layer}': {module_name}"
                            )

                        # Check cross-feature imports
                        if (
                            layer == LayerType.FEATURES.value
                            and imported_layer == LayerType.FEATURES.value
                            and not self._is_same_feature(str(file_path), module_name)
                        ):
                            violations.append(
                                f"Cross-feature import detected: {module_name}"
                            )

        return violations

    def _validate_naming(self, file_path: Path) -> list[str]:
        """Validate naming conventions in a file.

        Args:
            file_path: Path to the file to validate

        Returns:
            List of warning messages
        """
        warnings: list[str] = []

        # Determine expected naming based on file location
        file_name = file_path.stem
        if file_name.startswith("_"):
            return warnings  # Skip private files

        layer = self._get_layer_from_path(str(file_path))
        if not layer:
            return warnings

        try:
            with open(file_path, encoding="utf-8") as f:
                content = f.read()
            tree = ast.parse(content, filename=str(file_path))
        except (OSError, SyntaxError):
            return warnings

        # Check class naming conventions
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                class_name = node.name
                expected_pattern = self._get_expected_pattern(
                    layer, file_name, class_name
                )
                if expected_pattern and not expected_pattern.match(class_name):
                    warnings.append(
                        f"{file_path}:{node.lineno} - "
                        f"Class '{class_name}' doesn't follow naming convention"
                    )

        return warnings

    def _validate_layer_structure(self, file_path: Path) -> list[str]:
        """Validate that file is in the correct layer structure.

        Args:
            file_path: Path to the file to validate

        Returns:
            List of violation messages
        """
        violations: list[str] = []

        # Check if file is in a recognized layer
        layer = self._get_layer_from_path(str(file_path))
        if not layer and "pattern_stack" in str(file_path):
            # File is in pattern_stack but not in a recognized layer
            parts = file_path.parts
            if "pattern_stack" in parts:
                idx = parts.index("pattern_stack")
                # Allow root-level files in pattern_stack directory
                if idx + 1 == len(parts) - 1:
                    # This is a file directly in pattern_stack/ - that's OK
                    return violations
                # Check subdirectories
                if idx + 1 < len(parts) and parts[idx + 1] not in [
                    "__tests__",
                    "testing",
                    "core",
                    "cli",
                    "mypy_plugin",
                ]:
                    violations.append(
                        f"{file_path} - File not in recognized layer structure"
                    )

        return violations

    def _get_layer_from_path(self, file_path: str) -> str | None:
        """Extract the layer name from a file path.

        Args:
            file_path: Path to the source file

        Returns:
            The layer name if found, None otherwise
        """
        path_parts = Path(file_path).parts

        for part in path_parts:
            if part in self.LAYER_HIERARCHY:
                return part

        return None

    def _get_layer_from_module(self, module_name: str) -> str | None:
        """Extract layer from module name.

        Args:
            module_name: Python module name

        Returns:
            The layer name if found, None otherwise
        """
        parts = module_name.split(".")

        for part in parts:
            if part in self.LAYER_HIERARCHY:
                return part

        return None

    def _is_same_feature(self, file_path: str, module_name: str) -> bool:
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

    def _get_module_name(self, node: ast.Import | ast.ImportFrom) -> str | None:
        """Extract module name from import node.

        Args:
            node: AST import node

        Returns:
            Module name or None
        """
        if isinstance(node, ast.Import):
            if node.names:
                return node.names[0].name
        elif isinstance(node, ast.ImportFrom) and node.module:
            return node.module
        return None

    def _get_expected_pattern(
        self, layer: str, file_name: str, class_name: str
    ) -> re.Pattern[str] | None:
        """Get expected naming pattern for a class.

        Args:
            layer: The layer the file is in
            file_name: Name of the file
            class_name: Name of the class

        Returns:
            Regex pattern or None
        """
        if layer == LayerType.FEATURES.value:
            if file_name == "service":
                return self.NAMING_PATTERNS["service"]
            if file_name == "models":
                return self.NAMING_PATTERNS["model"]
            if file_name.endswith("_schema"):
                return self.NAMING_PATTERNS["schema"]
        elif layer == LayerType.MOLECULES.value:
            if "api" in file_name:
                return self.NAMING_PATTERNS["api"]
            if "workflow" in file_name:
                return self.NAMING_PATTERNS["workflow"]

        return None


def assert_follows_atomic_architecture(file_path: str | Path) -> None:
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
    # Import here to avoid circular import
    from pattern_stack.testing.architecture.validator import AtomicArchitectureValidator

    violations = AtomicArchitectureValidator.validate_imports(str(file_path))

    if violations:
        raise AssertionError(
            "Atomic architecture violations found:\n" + "\n".join(violations)
        )
