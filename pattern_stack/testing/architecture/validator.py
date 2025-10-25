"""Backward compatibility wrapper for architecture validator.

This module provides backward compatibility for code using the old location.
The actual implementation has been moved to pattern_stack.core.validator.

This file will be removed in a future version.
"""

import sys
import warnings
from typing import ClassVar

from pattern_stack.core.validator import (
    ArchitectureValidator,
    assert_follows_atomic_architecture,
)

# Only warn if imported from outside the testing.architecture package
# This prevents self-referential warnings from the __init__.py
_calling_module = sys._getframe(1).f_globals.get("__name__", "")
if not _calling_module.startswith("pattern_stack.testing.architecture"):
    warnings.warn(
        "pattern_stack.testing.architecture.validator is deprecated. "
        "Use pattern_stack.core.validator instead.",
        DeprecationWarning,
        stacklevel=2,
    )


class AtomicArchitectureValidator:
    """Backward compatibility wrapper for the old validator API."""

    LAYER_HIERARCHY: ClassVar[list[str]] = ArchitectureValidator.LAYER_HIERARCHY

    @classmethod
    def get_layer_from_path(cls, file_path: str) -> str | None:
        """Extract the layer name from a file path."""
        # If the method is being mocked, the mock will override this implementation
        validator = ArchitectureValidator()
        return validator._get_layer_from_path(file_path)

    @classmethod
    def validate_imports(cls, file_path: str) -> list[str]:
        """Validate that a file follows atomic architecture import rules."""
        # We need to support the old behavior where tests mock the helper methods
        # on this class, so we'll replicate the old logic here
        violations: list[str] = []

        layer = cls.get_layer_from_path(file_path)
        if not layer:
            return violations

        layer_index = cls.LAYER_HIERARCHY.index(layer)

        try:
            with open(file_path) as f:
                content = f.read()
            import ast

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
        """Extract layer from module name."""
        validator = ArchitectureValidator()
        return validator._get_layer_from_module(module_name)

    @classmethod
    def is_same_feature(cls, file_path: str, module_name: str) -> bool:
        """Check if file and imported module are from the same feature."""
        validator = ArchitectureValidator()
        return validator._is_same_feature(file_path, module_name)


__all__ = [
    "ArchitectureValidator",
    "AtomicArchitectureValidator",
    "assert_follows_atomic_architecture",
]
