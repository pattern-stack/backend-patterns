"""Enhanced Atomic Architecture Linter for enforcing architecture boundaries."""

import ast
import os
from pathlib import Path
from typing import Any, ClassVar

import yaml
from jsonschema import ValidationError, validate

from pattern_stack.tools.linters.atomic_linter_schema import ATOMIC_LINTER_SCHEMA


class AtomicArchitectureLinter:
    """Enhanced linter for enforcing atomic architecture rules."""

    LAYER_HIERARCHY: ClassVar[list[str]] = [
        "atoms",
        "features",
        "molecules",
        "organisms",
    ]

    # Modules that have special import privileges (can import from anywhere)
    PRIVILEGED_MODULES: ClassVar[set[str]] = {
        "pattern_stack.core",  # Framework infrastructure
        "pattern_stack.testing",  # Testing utilities
        "pattern_stack.__tests__",  # Test files
        "pattern_stack.tools",  # Development tools
    }

    # Methods allowed in models (property getters and special methods)
    ALLOWED_MODEL_METHODS: ClassVar[set[str]] = {
        "__init__",
        "__str__",
        "__repr__",
        "__eq__",
        "__hash__",
        "__lt__",
        "__le__",
        "__gt__",
        "__ge__",
        "__bool__",
        "__getattr__",
        "__setattr__",
        "__delattr__",
        "model_config",
        "model_validator",
        "model_serializer",
        # Pydantic v2 methods
        "model_dump",
        "model_dump_json",
        "model_validate",
        "model_validate_json",
        "model_fields",
        "model_computed_fields",
        # SQLAlchemy methods
        "__tablename__",
        "__table_args__",
    }

    # Keywords that indicate business logic
    BUSINESS_LOGIC_KEYWORDS: ClassVar[set[str]] = {
        "validate",
        "check",
        "verify",
        "calculate",
        "process",
        "transform",
        "convert",
        "parse",
        "format",
        "handle",
        "can_",
        "is_allowed",
        "has_permission",
        "authorize",
        "apply",
        "execute",
        "perform",
    }

    def __init__(self, config_path: str | None = None):
        """Initialize the linter with optional configuration."""
        self.config = self._load_config(config_path)
        self.violations: list[dict[str, Any]] = []

    def _load_config(self, config_path: str | None) -> dict[str, Any]:
        """Load configuration from YAML file."""
        default_config = {
            "rules": {
                "enforce_layer_hierarchy": True,
                "check_cross_feature_imports": True,
                "validate_model_methods": True,
                "check_service_api_separation": True,
                "check_business_logic_in_models": True,
                "check_pattern_usage": True,  # Pattern-stack specific
            },
            "allowed_model_methods": list(self.ALLOWED_MODEL_METHODS),
            "exclude_patterns": [
                "__pycache__",
                ".git",
                ".pytest_cache",
                ".mypy_cache",
                ".venv",
                "venv",
                "node_modules",
                "migrations",
                "alembic",
                ".ruff_cache",
                "__tests__",
                "htmlcov",
                "logs",
            ],
        }

        if config_path and Path(config_path).exists():
            try:
                with open(config_path) as f:
                    user_config = yaml.safe_load(f) or {}
                    self._validate_config(user_config)
                    # Deep merge user config with defaults
                    default_config = self._merge_configs(default_config, user_config)
            except yaml.YAMLError as e:
                raise ValueError(
                    f"Invalid YAML in configuration file {config_path}: {e}"
                ) from e
            except OSError as e:
                raise ValueError(
                    f"Cannot read configuration file {config_path}: {e}"
                ) from e

        return default_config

    def _merge_configs(self, default: dict, user: dict) -> dict:
        """Deep merge user config with default config."""
        result = default.copy()
        for key, value in user.items():
            if (
                key in result
                and isinstance(result[key], dict)
                and isinstance(value, dict)
            ):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        return result

    def _validate_config(self, config: dict[str, Any]) -> None:
        """Validate configuration structure and values using JSON Schema."""
        try:
            validate(instance=config, schema=ATOMIC_LINTER_SCHEMA)
        except ValidationError as e:
            # Extract the most relevant error information
            path = (
                " -> ".join(str(p) for p in e.absolute_path)
                if e.absolute_path
                else "root"
            )
            error_msg = f"Configuration validation error at '{path}': {e.message}"

            # Add helpful context for common errors
            if "Additional properties are not allowed" in str(e.message):
                # Handle unknown properties error
                if e.absolute_path:
                    # Error is in a nested object
                    parent_path = " -> ".join(str(p) for p in e.absolute_path)
                    # Extract the unknown key from the error message
                    import re

                    match = re.search(r"'(\w+)' was unexpected", e.message)
                    if match:
                        error_msg = f"Unknown configuration key '{match.group(1)}' in '{parent_path}'"
                    else:
                        error_msg = f"Unknown configuration key in '{parent_path}'"
                else:
                    # Error is at root level
                    # Extract the unknown key from the error message
                    import re

                    match = re.search(r"'(\w+)' was unexpected", e.message)
                    if match:
                        error_msg = f"Unknown configuration key: '{match.group(1)}'"
                    else:
                        error_msg = "Configuration contains unknown keys"
            elif "type" in str(e.message):
                expected_type = e.schema.get("type", "unknown")
                actual_type = type(e.instance).__name__
                error_msg = f"Invalid type at '{path}': expected {expected_type}, got {actual_type}"

            raise ValueError(error_msg) from e

    def lint_file(self, file_path: str) -> list[dict[str, Any]]:
        """Lint a single Python file and return violations."""
        self.violations = []

        if not file_path.endswith(".py"):
            return self.violations

        # Check if file is in a privileged module
        is_privileged = any(pattern in file_path for pattern in self.PRIVILEGED_MODULES)

        layer = self._get_layer_from_path(file_path)

        # If not in a layer and not privileged, skip
        if not layer and not is_privileged:
            return self.violations

        try:
            with open(file_path) as f:
                content = f.read()
                tree = ast.parse(content, filename=file_path)

            # Run various checks based on configuration
            # Skip layer hierarchy checks for privileged modules
            if (
                not is_privileged
                and layer
                and self.config["rules"]["enforce_layer_hierarchy"]
            ):
                self._check_layer_imports(tree, file_path, layer)

            if (
                self.config["rules"]["validate_model_methods"]
                and "models.py" in file_path
            ):
                self._check_model_methods(tree, file_path, content)

            if self.config["rules"]["check_service_api_separation"] and layer:
                self._check_service_api_separation(tree, file_path, layer)

            if self.config["rules"]["check_pattern_usage"] and layer:
                self._check_pattern_usage(tree, file_path, layer)

        except (SyntaxError, TypeError) as e:
            self.violations.append(
                {
                    "file": file_path,
                    "line": getattr(e, "lineno", 0),
                    "column": getattr(e, "offset", 0) or 0,
                    "rule": "parse_error",
                    "message": f"Python syntax error: {e}",
                    "severity": "error",
                }
            )
        except (OSError, PermissionError) as e:
            self.violations.append(
                {
                    "file": file_path,
                    "line": 0,
                    "column": 0,
                    "rule": "file_access_error",
                    "message": f"Cannot access file: {e}",
                    "severity": "error",
                }
            )
        except Exception as e:
            # Log unexpected errors for debugging while still continuing
            self.violations.append(
                {
                    "file": file_path,
                    "line": 0,
                    "column": 0,
                    "rule": "unexpected_error",
                    "message": f"Unexpected error during analysis: {e}",
                    "severity": "error",
                }
            )

        return self.violations

    def _get_layer_from_path(self, file_path: str) -> str | None:
        """Extract the layer name from a file path."""
        path_parts = Path(file_path).parts

        for part in path_parts:
            if part in self.LAYER_HIERARCHY:
                return part

        return None

    def _get_feature_from_path(self, file_path: str) -> str | None:
        """Extract the feature name from a file path."""
        path_parts = Path(file_path).parts

        for i, part in enumerate(path_parts):
            if part == "features" and i + 1 < len(path_parts):
                return path_parts[i + 1]

        return None

    def _check_layer_imports(self, tree: ast.AST, file_path: str, layer: str) -> None:
        """Check for violations of layer hierarchy in imports."""
        layer_index = self.LAYER_HIERARCHY.index(layer)

        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module_name = self._get_module_name(node)

                # Check pattern_stack imports
                if module_name and module_name.startswith("pattern_stack."):
                    # Skip if importing from privileged modules
                    if any(
                        module_name.startswith(privileged)
                        for privileged in self.PRIVILEGED_MODULES
                    ):
                        continue

                    imported_layer = self._get_layer_from_module(module_name)

                    if imported_layer:
                        imported_index = self.LAYER_HIERARCHY.index(imported_layer)

                        # Check layer hierarchy
                        if imported_index > layer_index:
                            self.violations.append(
                                {
                                    "file": file_path,
                                    "line": node.lineno,
                                    "column": node.col_offset,
                                    "rule": "layer_hierarchy",
                                    "message": f"Layer '{layer}' cannot import from higher layer '{imported_layer}': {module_name}",
                                    "severity": "error",
                                }
                            )

                        # Check cross-feature imports
                        if (
                            self.config["rules"]["check_cross_feature_imports"]
                            and layer == "features"
                            and imported_layer == "features"
                            and not self._is_same_feature(file_path, module_name)
                        ):
                            self.violations.append(
                                {
                                    "file": file_path,
                                    "line": node.lineno,
                                    "column": node.col_offset,
                                    "rule": "cross_feature_import",
                                    "message": f"Cross-feature import detected: {module_name}",
                                    "severity": "error",
                                }
                            )

    def _check_model_methods(self, tree: ast.AST, file_path: str, content: str) -> None:
        """Check that models only contain allowed methods."""

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                # Check if this is likely a model class
                is_model = any(
                    isinstance(base, ast.Name)
                    and base.id in ["Base", "Model", "BasePattern"]
                    for base in node.bases
                ) or any(
                    isinstance(base, ast.Attribute)
                    and base.attr in ["Base", "Model", "BasePattern"]
                    for base in node.bases
                )

                if is_model:
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            # Check if it's a property
                            is_property = any(
                                isinstance(dec, ast.Name) and dec.id == "property"
                                for dec in item.decorator_list
                            ) or any(
                                isinstance(dec, ast.Attribute)
                                and dec.attr == "property"
                                for dec in item.decorator_list
                            )

                            # Check if it's a validator or computed field (Pydantic)
                            is_validator = any(
                                (
                                    isinstance(dec, ast.Name)
                                    and "validator" in dec.id.lower()
                                )
                                or (
                                    isinstance(dec, ast.Attribute)
                                    and "validator" in dec.attr.lower()
                                )
                                or (
                                    isinstance(dec, ast.Name)
                                    and "computed" in dec.id.lower()
                                )
                                or (
                                    isinstance(dec, ast.Attribute)
                                    and "computed" in dec.attr.lower()
                                )
                                for dec in item.decorator_list
                            )

                            # Check if method is allowed
                            if (
                                not is_property
                                and not is_validator
                                and item.name
                                not in self.config.get(
                                    "allowed_model_methods", self.ALLOWED_MODEL_METHODS
                                )
                                and self.config["rules"][
                                    "check_business_logic_in_models"
                                ]
                            ):
                                method_content = ast.get_source_segment(content, item)
                                if method_content and any(
                                    keyword in method_content.lower()
                                    for keyword in self.BUSINESS_LOGIC_KEYWORDS
                                ):
                                    self.violations.append(
                                        {
                                            "file": file_path,
                                            "line": item.lineno,
                                            "column": item.col_offset,
                                            "rule": "business_logic_in_model",
                                            "message": f"Business logic detected in model method '{item.name}'. Models should only contain data.",
                                            "severity": "error",
                                        }
                                    )
                                else:
                                    self.violations.append(
                                        {
                                            "file": file_path,
                                            "line": item.lineno,
                                            "column": item.col_offset,
                                            "rule": "model_method",
                                            "message": f"Model method '{item.name}' is not a property or allowed special method",
                                            "severity": "warning",
                                        }
                                    )

    def _check_service_api_separation(
        self, tree: ast.AST, file_path: str, layer: str
    ) -> None:
        """Check for proper separation between services and API facades."""
        if layer != "features" or "service" not in file_path.lower():
            return

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Check for permission/authorization checks in service layer
                for child in ast.walk(node):
                    if isinstance(child, ast.Str) and any(
                        keyword in child.s.lower()
                        for keyword in [
                            "permission",
                            "authorize",
                            "forbidden",
                            "unauthorized",
                        ]
                    ):
                        self.violations.append(
                            {
                                "file": file_path,
                                "line": child.lineno,
                                "column": child.col_offset,
                                "rule": "permission_in_service",
                                "message": "Permission check detected in service layer. Move to API facade.",
                                "severity": "warning",
                            }
                        )

                    # Check for raising permission errors
                    if (
                        isinstance(child, ast.Raise)
                        and child.exc
                        and isinstance(child.exc, ast.Call)
                        and isinstance(child.exc.func, ast.Name)
                        and "permission" in child.exc.func.id.lower()
                    ):
                        self.violations.append(
                            {
                                "file": file_path,
                                "line": child.lineno,
                                "column": child.col_offset,
                                "rule": "permission_in_service",
                                "message": "Permission error raised in service layer. Services should not handle permissions.",
                                "severity": "error",
                            }
                        )

    def _check_pattern_usage(self, tree: ast.AST, file_path: str, layer: str) -> None:
        """Check for proper usage of pattern-stack patterns."""
        # This is a new check specific to pattern-stack
        if layer != "atoms" or "patterns" not in file_path:
            return

        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ClassDef)
                and "Pattern" in node.name
                and not any(
                    (isinstance(base, ast.Name) and "Pattern" in base.id)
                    or (isinstance(base, ast.Attribute) and "Pattern" in base.attr)
                    for base in node.bases
                )
            ):
                self.violations.append(
                    {
                        "file": file_path,
                        "line": node.lineno,
                        "column": node.col_offset,
                        "rule": "pattern_inheritance",
                        "message": f"Pattern class '{node.name}' should inherit from a base pattern",
                        "severity": "warning",
                    }
                )

    def _get_module_name(self, node: ast.Import | ast.ImportFrom) -> str | None:
        """Extract module name from import node."""
        if isinstance(node, ast.Import):
            return node.names[0].name if node.names else None
        # ast.ImportFrom
        return node.module

    def _get_layer_from_module(self, module_name: str) -> str | None:
        """Extract layer from module name."""
        parts = module_name.split(".")

        for part in parts:
            if part in self.LAYER_HIERARCHY:
                return part

        return None

    def _is_same_feature(self, file_path: str, module_name: str) -> bool:
        """Check if file and imported module are from the same feature."""
        file_feature = self._get_feature_from_path(file_path)

        module_parts = module_name.split(".")
        module_feature = None

        for i, part in enumerate(module_parts):
            if part == "features" and i + 1 < len(module_parts):
                module_feature = module_parts[i + 1]
                break

        return file_feature == module_feature

    def lint_directory(self, directory: str) -> list[dict[str, Any]]:
        """Lint all Python files in a directory recursively."""
        all_violations = []
        exclude_patterns = self.config.get("exclude_patterns", [])

        for root, dirs, files in os.walk(directory):
            # Skip directories that match exclude patterns
            dirs[:] = [
                d for d in dirs if not any(pattern in d for pattern in exclude_patterns)
            ]

            # Skip root directories that match exclude patterns
            if any(pattern in root for pattern in exclude_patterns):
                continue

            for file in files:
                if file.endswith(".py") and not file.startswith("."):
                    file_path = os.path.join(root, file)
                    violations = self.lint_file(file_path)
                    all_violations.extend(violations)

        return all_violations

    def format_violations(
        self, violations: list[dict[str, Any]], no_color: bool = False
    ) -> str:
        """Format violations for display."""
        # Define icons based on no_color flag
        if no_color:
            icons = {
                "success": "[PASS]",
                "error": "[FAIL]",
                "file": "[FILE]",
                "error_severity": "[ERROR]",
                "warning_severity": "[WARN]",
            }
        else:
            icons = {
                "success": "✅",
                "error": "❌",
                "file": "📄",
                "error_severity": "🔴",
                "warning_severity": "🟡",
            }

        if not violations:
            return f"{icons['success']} No atomic architecture violations found!"

        output = []
        output.append(
            f"\n{icons['error']} Found {len(violations)} atomic architecture violations:\n"
        )

        # Group by file
        by_file: dict[str, list[dict[str, Any]]] = {}
        for violation in violations:
            file_path = violation["file"]
            if file_path not in by_file:
                by_file[file_path] = []
            by_file[file_path].append(violation)

        for file_path, file_violations in by_file.items():
            output.append(f"\n{icons['file']} {file_path}")
            for v in file_violations:
                severity_icon = (
                    icons["error_severity"]
                    if v["severity"] == "error"
                    else icons["warning_severity"]
                )
                output.append(
                    f"  {severity_icon} Line {v['line']}: {v['message']} [{v['rule']}]"
                )

        return "\n".join(output)
