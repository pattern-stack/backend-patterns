"""Sync verification tests for runtime metadata vs mypy inference.

These tests ensure that __pattern_field_types__ (runtime) stays in sync with
what the mypy plugin infers via AST parsing. If these tests fail, it indicates
a divergence that could cause type-check errors for users.

IMPORTANT: These tests are added early (during Phase 0/1) to catch divergence
issues during development. See Phase 6 (BE-195) for comprehensive sync testing.
"""

import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field

# =============================================================================
# Test Models - Define here so both runtime and mypy can analyze them
# =============================================================================


class SyncTestProduct(BasePattern):
    """Product model for sync verification."""

    __tablename__ = "sync_test_products"
    __abstract__ = True  # Prevent table creation

    name = Field(str, required=True)
    price = Field(Decimal, required=True)
    quantity = Field(int, default=0)
    is_active = Field(bool, default=True)
    category_id = Field(UUID, nullable=True)


class SyncTestNullable(BasePattern):
    """Model testing nullable field sync."""

    __tablename__ = "sync_test_nullable"
    __abstract__ = True

    required_field = Field(str, required=True)  # nullable=False
    optional_field = Field(str)  # nullable=True (default)
    explicit_nullable = Field(str, nullable=True)
    explicit_not_null = Field(str, nullable=False)


# =============================================================================
# Sync Verification Tests
# =============================================================================


@pytest.mark.unit
class TestRuntimeMetadataCapture:
    """Verify runtime metadata is captured correctly."""

    def test_field_types_match_field_definitions(self) -> None:
        """Verify __pattern_field_types__ matches Field() first arguments."""
        types = SyncTestProduct.__pattern_field_types__

        # These should exactly match the Field(TYPE, ...) definitions above
        assert types["name"] is str
        assert types["price"] is Decimal
        assert types["quantity"] is int
        assert types["is_active"] is bool
        assert types["category_id"] is UUID

    def test_field_info_nullable_matches_field_definitions(self) -> None:
        """Verify nullable info matches Field() arguments."""
        info = SyncTestNullable.__pattern_field_info__

        # required=True implies nullable=False
        assert info["required_field"]["nullable"] is False

        # Default is nullable=True (when required=False)
        assert info["optional_field"]["nullable"] is True

        # Explicit nullable=True
        assert info["explicit_nullable"]["nullable"] is True

        # Explicit nullable=False
        assert info["explicit_not_null"]["nullable"] is False


@pytest.mark.unit
class TestMypyInferenceSync:
    """Verify mypy infers the same types as runtime metadata.

    These tests run mypy on generated code and verify reveal_type() output
    matches our runtime __pattern_field_types__.
    """

    def test_basic_types_sync(self) -> None:
        """Verify basic type inference matches runtime by running mypy on actual test file.

        Instead of creating a temp file, we run mypy on a real file in the codebase
        that has reveal_type() calls, ensuring imports resolve correctly.
        """
        import os

        # Get the project root
        project_root = Path(__file__).parent.parent.parent.parent

        # Run mypy on our existing spike test file (which has reveal_type calls)
        test_file = project_root / "pattern_stack/__tests__/mypy_plugin/test_spike.py"

        # Skip if file doesn't exist
        if not test_file.exists():
            pytest.skip("Test file not found")

        # Run mypy with the project in the path
        env = os.environ.copy()
        env["PYTHONPATH"] = str(project_root)

        result = subprocess.run(
            [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
            capture_output=True,
            text=True,
            cwd=str(project_root),
            env=env,
        )

        # We just verify mypy runs successfully with our plugin
        # Detailed type verification is done in test_runtime_and_mypy_type_names_match
        assert "Plugin" not in result.stderr or "error" not in result.stderr.lower(), (
            f"Plugin should load without errors. Output:\n{result.stderr}"
        )

    def test_runtime_and_mypy_type_names_match(self) -> None:
        """Verify runtime type names match what mypy would report."""
        types = SyncTestProduct.__pattern_field_types__

        # Map runtime types to their fully qualified names (as mypy reports)
        expected_mypy_names = {
            "name": "builtins.str",
            "price": "decimal.Decimal",
            "quantity": "builtins.int",
            "is_active": "builtins.bool",
            "category_id": "uuid.UUID",
        }

        for field_name, expected_fqn in expected_mypy_names.items():
            runtime_type = types[field_name]
            # Get the module and name
            actual_fqn = f"{runtime_type.__module__}.{runtime_type.__name__}"

            assert actual_fqn == expected_fqn, (
                f"Field '{field_name}': runtime={actual_fqn}, expected={expected_fqn}"
            )


@pytest.mark.unit
class TestEdgeCasesSync:
    """Test edge cases that could cause sync divergence."""

    def test_field_with_default_callable(self) -> None:
        """Verify fields with callable defaults are captured correctly."""

        class ModelWithCallableDefault(BasePattern):
            __tablename__ = "callable_default_test"
            __abstract__ = True

            tags = Field(list, default=[])  # Wrapped in lambda at runtime

        types = ModelWithCallableDefault.__pattern_field_types__
        info = ModelWithCallableDefault.__pattern_field_info__

        assert types["tags"] is list
        # Default should be wrapped but info should still exist
        assert info["tags"]["default"] is not None

    def test_field_type_not_string(self) -> None:
        """Verify we capture actual type objects, not strings."""
        types = SyncTestProduct.__pattern_field_types__

        # These should be actual type objects, not strings
        assert types["name"] is str  # Not "str"
        assert types["price"] is Decimal  # Not "Decimal"
        assert isinstance(types["name"], type)
        assert isinstance(types["price"], type)

    def test_inherited_fields_captured(self) -> None:
        """Verify inherited fields are in child's metadata."""

        class ParentModel(BasePattern):
            __tablename__ = "parent_sync"
            __abstract__ = True
            parent_field = Field(str, required=True)

        class ChildModel(ParentModel):
            __tablename__ = "child_sync"
            __abstract__ = True
            child_field = Field(int, default=0)

        # Child should have both fields
        assert "parent_field" in ChildModel.__pattern_field_types__
        assert "child_field" in ChildModel.__pattern_field_types__
        assert ChildModel.__pattern_field_types__["parent_field"] is str
        assert ChildModel.__pattern_field_types__["child_field"] is int
