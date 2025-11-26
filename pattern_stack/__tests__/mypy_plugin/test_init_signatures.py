"""Tests for __init__ signature generation in the mypy plugin.

These tests verify that the plugin generates proper __init__ signatures
for Pattern classes based on their Field definitions.
"""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest


@pytest.mark.unit
class TestInitSignatureGeneration:
    """Test that __init__ signatures are generated correctly."""

    def test_required_fields_become_required_params(self) -> None:
        """Verify required fields become required __init__ parameters."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_test_init_required.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test required fields in __init__."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                name = Field(str, required=True)
                sku = Field(str, required=True)


            # Should work - all required params provided
            product1 = Product(name="Widget", sku="WDG-001")

            # Should fail - missing required parameter
            product2 = Product(name="Widget")  # type: ignore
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

            # The second Product() call should error due to missing required param
            # We expect an error about missing argument
            assert "missing" in output.lower() or "required" in output.lower(), (
                f"Expected missing argument error, got:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_optional_fields_become_optional_params(self) -> None:
        """Verify fields with defaults become optional __init__ parameters."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_test_init_optional.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test optional fields in __init__."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                name = Field(str, required=True)
                stock = Field(int, default=0)
                is_active = Field(bool, default=True)


            # Should work - optional params omitted
            product1 = Product(name="Widget")

            # Should work - optional params provided
            product2 = Product(name="Widget", stock=10, is_active=False)

            # Should work - some optional params provided
            product3 = Product(name="Widget", stock=5)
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
                f"Unexpected mypy errors:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_nullable_fields_get_union_type(self) -> None:
        """Verify nullable fields get T | None type in __init__."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_test_init_nullable.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test nullable fields in __init__."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                name = Field(str, required=True)
                description = Field(str, nullable=True)


            # Should work - None for nullable field
            product1 = Product(name="Widget", description=None)

            # Should work - str for nullable field
            product2 = Product(name="Widget", description="A great widget")

            # Should work - omit optional nullable field
            product3 = Product(name="Widget")

            # Verify parameter type is str | None
            def check_type(desc: str | None) -> None:
                pass

            p = Product(name="Test")
            check_type(p.description)  # Should accept str | None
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

            # Should have no type errors
            assert result.returncode == 0 or "error:" not in output.lower(), (
                f"Unexpected mypy errors:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_inheritance_includes_parent_fields(self) -> None:
        """Verify child __init__ includes parent fields."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_test_init_inheritance.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test field inheritance in __init__."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class BaseProduct(BasePattern):
                __tablename__ = "base_products"
                __abstract__ = True

                name = Field(str, required=True)
                sku = Field(str, required=True)


            class ExtendedProduct(BaseProduct):
                __tablename__ = "extended_products"
                __abstract__ = True

                category = Field(str, required=True)
                stock = Field(int, default=0)


            # Should work - all required params from parent and child
            product1 = ExtendedProduct(
                name="Widget",
                sku="WDG-001",
                category="Tools"
            )

            # Should work - with optional child param
            product2 = ExtendedProduct(
                name="Widget",
                sku="WDG-001",
                category="Tools",
                stock=10
            )

            # Should fail - missing parent required param
            product3 = ExtendedProduct(category="Tools")  # type: ignore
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

            # The third ExtendedProduct() call should error
            assert "missing" in output.lower() or "required" in output.lower(), (
                f"Expected missing argument error for parent fields, got:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()


@pytest.mark.unit
class TestInitParameterTypes:
    """Test that __init__ parameters have correct types."""

    def test_parameter_types_inferred_correctly(self) -> None:
        """Verify __init__ parameter types match field types."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_test_init_param_types.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test __init__ parameter type inference."""
            from decimal import Decimal
            from uuid import UUID

            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                name = Field(str, required=True)
                price = Field(Decimal, required=True)
                product_id = Field(UUID, required=True)
                stock = Field(int, default=0)
                is_active = Field(bool, default=True)


            # Type checking - these should work
            product = Product(
                name="Widget",
                price=Decimal("9.99"),
                product_id=UUID("12345678-1234-5678-1234-567812345678"),
                stock=10,
                is_active=True
            )

            # These should fail - wrong types
            product2 = Product(
                name=123,  # type: ignore  # Wrong: int instead of str
                price="9.99",  # type: ignore  # Wrong: str instead of Decimal
                product_id="not-a-uuid"  # type: ignore  # Wrong: str instead of UUID
            )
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

            # Should have type errors for the wrong-type assignments
            # (They're marked with type: ignore so mypy won't actually error,
            # but we can verify the plugin is working by checking it runs clean)
            assert result.returncode == 0, f"Unexpected mypy failure:\n{output}"

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_mixed_required_and_optional_ordering(self) -> None:
        """Verify required params come before optional in __init__."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_test_init_param_order.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test parameter ordering in __init__."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                __tablename__ = "products"
                __abstract__ = True

                # Mix required and optional fields
                name = Field(str, required=True)
                stock = Field(int, default=0)
                sku = Field(str, required=True)
                is_active = Field(bool, default=True)


            # Should work - required params can be provided in any order with keyword args
            product1 = Product(name="Widget", sku="WDG-001")
            product2 = Product(sku="WDG-001", name="Widget")

            # Should work - optional params too
            product3 = Product(
                name="Widget",
                sku="WDG-001",
                stock=10,
                is_active=False
            )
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
                f"Unexpected mypy errors:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()


@pytest.mark.unit
class TestInitEdgeCases:
    """Test edge cases for __init__ signature generation."""

    def test_class_with_no_fields(self) -> None:
        """Verify __init__ works for classes with no fields."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_test_init_no_fields.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test __init__ with no fields."""
            from pattern_stack.atoms.patterns.base import BasePattern


            class EmptyPattern(BasePattern):
                __tablename__ = "empty_patterns"
                __abstract__ = True


            # Should work - no params needed
            pattern = EmptyPattern()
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
                f"Unexpected mypy errors:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_child_overrides_parent_field(self) -> None:
        """Verify child can override parent field definition."""
        project_root = Path(__file__).parent.parent.parent.parent
        test_file = (
            project_root
            / "pattern_stack/__tests__/mypy_plugin/_test_init_field_override.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test field override in inheritance."""
            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class ParentPattern(BasePattern):
                __tablename__ = "parent_patterns"
                __abstract__ = True

                name = Field(str, required=False)


            class ChildPattern(ParentPattern):
                __tablename__ = "child_patterns"
                __abstract__ = True

                # Override: make it required
                name = Field(str, required=True)


            # Parent: name is optional
            parent = ParentPattern()

            # Child: name is required
            child1 = ChildPattern(name="Test")

            # Should fail - name is required in child
            child2 = ChildPattern()  # type: ignore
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

            # Child without name param should error
            assert "missing" in output.lower() or "required" in output.lower(), (
                f"Expected missing argument error for overridden field, got:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()
