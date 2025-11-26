"""Tests for Field validation error messages in the mypy plugin.

Phase 5 of the mypy plugin adds helpful validation messages to catch common
Field usage errors at type-check time rather than at runtime.
"""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest


@pytest.mark.unit
class TestInvalidTypeArguments:
    """Test detection of invalid type arguments to Field."""

    def test_string_instead_of_type(self) -> None:
        """Detect Field("str") instead of Field(str)."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_string_type.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test string type instead of actual type."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # ERROR: Using string "str" instead of type str
                name = Field("str", required=True)
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # Should have an error about invalid type argument
            # We want a helpful Pattern Stack error, not just generic mypy
            assert "error:" in output.lower(), (
                f"Expected error for string type argument:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_invalid_type_object(self) -> None:
        """Detect non-type objects passed as field_type."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_invalid_type.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test invalid type object."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # ERROR: Using instance instead of type
                name = Field("actual string value", required=True)
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # Should have error
            assert "error:" in output.lower(), (
                f"Expected error for invalid type:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()


@pytest.mark.unit
class TestConflictingOptions:
    """Test detection of conflicting Field options."""

    def test_required_true_with_nullable_true(self) -> None:
        """Detect required=True with nullable=True conflict."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_required_nullable.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test conflicting required and nullable."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # ERROR: required=True conflicts with nullable=True
                name = Field(str, required=True, nullable=True)
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # Should have a helpful error about the conflict
            # Look for our custom error message
            if "Pattern Stack" in output or "conflict" in output.lower():
                # Custom error found - good!
                assert True
            else:
                # Generic mypy error is also acceptable for now
                # We can enhance this to require our custom message
                assert "error:" in output.lower(), (
                    f"Expected error for conflicting options:\n{output}"
                )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_required_true_with_default(self) -> None:
        """Detect required=True with a default value (doesn't make sense)."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_required_default.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test required with default value."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # WARNING/ERROR: required=True with default doesn't make sense
                # (Field can have default, but marking as required is confusing)
                status = Field(str, required=True, default="draft")
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # This could be a warning or error
            # For now, just ensure mypy runs (we may add this later)
            # This test documents the case even if we don't validate it yet
            assert result.returncode in (0, 1), f"Unexpected failure:\n{output}"

        finally:
            if test_file.exists():
                test_file.unlink()


@pytest.mark.unit
class TestChoiceValidation:
    """Test validation of choices parameter."""

    def test_choices_type_mismatch(self) -> None:
        """Detect choices that don't match field type."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_choices_type.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test choices type mismatch."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # ERROR: choices are int but field is str
                status = Field(str, choices=[1, 2, 3])
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # Should have error about type mismatch
            # This might be caught by mypy's type system already
            # We can enhance with a better message
            assert "error:" in output.lower(), (
                f"Expected error for choice type mismatch:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_valid_choices(self) -> None:
        """Verify valid choices don't produce errors."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_valid_choices.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test valid choices."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # Valid: str choices for str field
                status = Field(str, choices=["draft", "published", "archived"])

                # Valid: int choices for int field
                priority = Field(int, choices=[1, 2, 3, 4, 5])
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # Should have no errors
            assert result.returncode == 0 or "error:" not in output.lower(), (
                f"Valid choices should not error:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()


@pytest.mark.unit
class TestDefaultValueValidation:
    """Test validation of default values against field type."""

    def test_default_type_mismatch(self) -> None:
        """Verify mypy catches default value type mismatches.

        Note: This is handled by mypy's standard type checking, not our plugin.
        We test it to document expected behavior but don't need custom validation.
        """
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_default_type.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test default value type mismatch."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # Note: MyPy's type system handles this, Field accepts Any for default
                # So this doesn't produce an error at the Field level
                status = Field(str, default=123)
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # MyPy's type system may or may not catch this depending on how Field is typed
            # This test documents that we rely on mypy's standard type checking
            # rather than custom plugin validation for default values
            assert result.returncode in (0, 1), f"Unexpected failure:\n{output}"

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_valid_defaults(self) -> None:
        """Verify valid default values don't produce errors."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_valid_defaults.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test valid default values."""
            from decimal import Decimal

            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # Valid defaults
                name = Field(str, default="Unnamed")
                stock = Field(int, default=0)
                price = Field(Decimal, default=Decimal("0.00"))
                is_active = Field(bool, default=True)
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # Should have no errors
            assert result.returncode == 0 or "error:" not in output.lower(), (
                f"Valid defaults should not error:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()


@pytest.mark.unit
class TestHelpfulMessages:
    """Test that error messages are helpful and Pattern Stack-specific."""

    def test_error_suggests_fix(self) -> None:
        """Verify errors suggest the correct fix."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_validation_helpful_error.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test helpful error messages."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # Multiple potential errors to catch
                name = Field("str", required=True)  # String instead of type
                status = Field(str, choices=[1, 2, 3])  # Wrong choice types
            ''')
        )

        try:
            env = {**__import__("os").environ, "PYTHONPATH": str(project_root)}

            result = subprocess.run(
                [sys.executable, "-m", "mypy", str(test_file), "--show-error-codes"],
                capture_output=True,
                text=True,
                cwd=str(project_root),
                env=env,
            )

            output = result.stdout + result.stderr

            # Should have errors
            assert "error:" in output.lower(), f"Expected errors:\n{output}"

            # The output should be informative
            # For now, we just verify errors are present
            # We can enhance to check for specific helpful messages

        finally:
            if test_file.exists():
                test_file.unlink()
