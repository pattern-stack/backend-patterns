import ast
from pathlib import Path
from typing import ClassVar


class AtomicArchitectureValidator:
    """Helper class to validate atomic architecture rules in tests."""

    LAYER_HIERARCHY: ClassVar[list[str]] = [
        "atoms",
        "features",
        "molecules",
        "organisms",
    ]

    @classmethod
    def get_layer_from_path(cls, file_path: str) -> str | None:
        """Extract the layer name from a file path."""
        path_parts = Path(file_path).parts

        for part in path_parts:
            if part in cls.LAYER_HIERARCHY:
                return part

        return None

    @classmethod
    def validate_imports(cls, file_path: str) -> list[str]:
        """Validate that a file follows atomic architecture import rules."""
        violations: list[str] = []

        layer = cls.get_layer_from_path(file_path)
        if not layer:
            return violations

        layer_index = cls.LAYER_HIERARCHY.index(layer)

        with open(file_path) as f:
            tree = ast.parse(f.read(), filename=file_path)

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
        parts = module_name.split(".")

        for part in parts:
            if part in cls.LAYER_HIERARCHY:
                return part

        return None

    @classmethod
    def is_same_feature(cls, file_path: str, module_name: str) -> bool:
        """Check if file and imported module are from the same feature."""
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
    """Assert that a file follows atomic architecture rules."""
    violations = AtomicArchitectureValidator.validate_imports(file_path)

    if violations:
        raise AssertionError(
            "Atomic architecture violations found:\n" + "\n".join(violations)
        )
