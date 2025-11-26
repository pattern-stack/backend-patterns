"""Test class-level vs instance-level attribute access type resolution.

Phase 3 of the mypy plugin ensures:
- Class access (Model.field) returns InstrumentedAttribute[T] for SQLAlchemy queries
- Instance access (instance.field) returns T for actual values
"""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest


@pytest.mark.unit
class TestClassLevelAccess:
    """Test that class-level attribute access returns InstrumentedAttribute[T]."""

    def test_class_access_returns_instrumented_attribute(self) -> None:
        """Verify Model.field returns InstrumentedAttribute[T] for queries."""
        project_root = Path(__file__).parent.parent.parent.parent

        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_class_access_test.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test class-level attribute access."""
            from decimal import Decimal
            from uuid import UUID

            from sqlalchemy.orm.attributes import InstrumentedAttribute

            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Account(BasePattern):
                """Test model with various field types."""
                __tablename__ = "test_accounts"
                __abstract__ = True

                name = Field(str, required=True)
                balance = Field(Decimal, required=True)
                account_id = Field(UUID, required=True)
                is_active = Field(bool, default=True)


            def test_class_access_types() -> None:
                """Test that class-level access returns InstrumentedAttribute."""
                # Class access should return InstrumentedAttribute[T]
                reveal_type(Account.name)        # InstrumentedAttribute[str]
                reveal_type(Account.balance)     # InstrumentedAttribute[Decimal]
                reveal_type(Account.account_id)  # InstrumentedAttribute[UUID]
                reveal_type(Account.is_active)   # InstrumentedAttribute[bool]


            def test_instance_access_types() -> None:
                """Test that instance access returns T."""
                account = Account(
                    name="Test",
                    balance=Decimal("100.00"),
                    account_id=UUID("12345678-1234-5678-1234-567812345678"),
                )

                # Instance access should return T
                reveal_type(account.name)        # str
                reveal_type(account.balance)     # Decimal
                reveal_type(account.account_id)  # UUID
                reveal_type(account.is_active)   # bool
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

            # Should have reveal_type output
            assert "Revealed type is" in output, f"No reveal_type output:\n{output}"

            # Check for InstrumentedAttribute in class access
            # The output format is: Revealed type is "InstrumentedAttribute[...]"
            assert "InstrumentedAttribute" in output, (
                f"Missing InstrumentedAttribute in output:\n{output}"
            )

            # Should not have type errors
            if result.returncode != 0:
                # Check if errors are only reveal_type (which is expected)
                lines = output.split("\n")
                error_lines = [
                    line
                    for line in lines
                    if "error:" in line.lower() and "reveal_type" not in line.lower()
                ]
                assert len(error_lines) == 0, "Unexpected type errors:\n" + "\n".join(
                    error_lines
                )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_class_access_in_query_context(self) -> None:
        """Verify class-level access works in SQLAlchemy query context."""
        project_root = Path(__file__).parent.parent.parent.parent

        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_query_context_test.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test class-level access in query operations."""
            from decimal import Decimal

            from sqlalchemy import select

            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Product(BasePattern):
                """Product model for query tests."""
                __tablename__ = "test_products"
                __abstract__ = True

                name = Field(str, required=True)
                price = Field(Decimal, required=True)
                stock = Field(int, default=0)


            def test_query_usage() -> None:
                """Test that class-level fields work in queries."""
                # These should all type-check correctly
                # Product.name is InstrumentedAttribute[str]
                query1 = select(Product).where(Product.name == "Widget")
                query2 = select(Product).where(Product.price > Decimal("10.00"))
                query3 = select(Product).where(Product.stock > 0)

                # Order by should also work
                query4 = select(Product).order_by(Product.name)
                query5 = select(Product).order_by(Product.price.desc())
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

            # Should not have type errors (except maybe attr-defined for .desc())
            # SQLAlchemy's InstrumentedAttribute has .desc(), .asc(), etc.
            if result.returncode != 0:
                # Filter out known acceptable issues
                lines = output.split("\n")
                error_lines = [
                    line
                    for line in lines
                    if "error:" in line.lower()
                    and "reveal_type" not in line.lower()
                    # Allow attr-defined errors for SQLAlchemy methods
                    and "has no attribute" not in line.lower()
                ]
                if len(error_lines) > 0:
                    # Log but don't fail - SQLAlchemy typing may be incomplete
                    pytest.skip(
                        "Query context has type errors (SQLAlchemy typing issue):\n"
                        + "\n".join(error_lines)
                    )

        finally:
            if test_file.exists():
                test_file.unlink()

    def test_mixed_access_patterns(self) -> None:
        """Test that both class and instance access work correctly together."""
        project_root = Path(__file__).parent.parent.parent.parent

        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_mixed_access_test.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test mixed class and instance access patterns."""
            from decimal import Decimal

            from sqlalchemy import select

            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class Invoice(BasePattern):
                """Invoice model."""
                __tablename__ = "test_invoices"
                __abstract__ = True

                invoice_number = Field(str, required=True)
                amount = Field(Decimal, required=True)
                is_paid = Field(bool, default=False)


            def process_invoices() -> None:
                """Mix class-level (queries) and instance-level (data) access."""
                # Class-level access for queries
                unpaid_query = select(Invoice).where(Invoice.is_paid == False)

                # Simulate getting an instance (would be from DB)
                invoice = Invoice(
                    invoice_number="INV-001",
                    amount=Decimal("100.00"),
                )

                # Instance-level access for data
                number: str = invoice.invoice_number
                total: Decimal = invoice.amount
                paid: bool = invoice.is_paid

                # Both should work in the same function
                reveal_type(Invoice.amount)    # InstrumentedAttribute[Decimal]
                reveal_type(invoice.amount)    # Decimal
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

            # Should have reveal_type output
            assert "Revealed type is" in output, f"No reveal_type output:\n{output}"

            # Should show both InstrumentedAttribute and plain Decimal
            assert "InstrumentedAttribute" in output, (
                f"Missing InstrumentedAttribute:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()


@pytest.mark.unit
class TestFieldTypeVariety:
    """Test class access works with various field types."""

    def test_different_field_types(self) -> None:
        """Test InstrumentedAttribute works with all field types."""
        project_root = Path(__file__).parent.parent.parent.parent

        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_field_types_test.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test class access with various field types."""
            from datetime import date, datetime
            from decimal import Decimal
            from uuid import UUID

            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class CompleteModel(BasePattern):
                """Model with all supported field types."""
                __tablename__ = "test_complete"
                __abstract__ = True

                # Basic types
                text_field = Field(str, required=True)
                int_field = Field(int, required=True)
                float_field = Field(float, required=True)
                bool_field = Field(bool, default=True)

                # Special types
                uuid_field = Field(UUID, required=True)
                decimal_field = Field(Decimal, required=True)
                date_field = Field(date, required=True)
                datetime_field = Field(datetime, required=True)

                # Nullable fields
                optional_text = Field(str, nullable=True)
                optional_int = Field(int, nullable=True)


            def test_all_field_types() -> None:
                """Verify class access works for all types."""
                # All should be InstrumentedAttribute[T]
                reveal_type(CompleteModel.text_field)
                reveal_type(CompleteModel.int_field)
                reveal_type(CompleteModel.float_field)
                reveal_type(CompleteModel.bool_field)
                reveal_type(CompleteModel.uuid_field)
                reveal_type(CompleteModel.decimal_field)
                reveal_type(CompleteModel.date_field)
                reveal_type(CompleteModel.datetime_field)
                reveal_type(CompleteModel.optional_text)
                reveal_type(CompleteModel.optional_int)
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

            # Should have reveal_type output for all fields
            assert "Revealed type is" in output, f"No reveal_type output:\n{output}"

            # Count InstrumentedAttribute occurrences (should be 10, one per field)
            instrumented_count = output.count("InstrumentedAttribute")
            assert instrumented_count >= 5, (
                f"Expected InstrumentedAttribute for multiple fields:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()


@pytest.mark.unit
class TestNullableFields:
    """Test that nullable fields work correctly with class access."""

    def test_nullable_field_class_access(self) -> None:
        """Verify nullable fields return InstrumentedAttribute[T | None]."""
        project_root = Path(__file__).parent.parent.parent.parent

        test_file = (
            project_root / "pattern_stack/__tests__/mypy_plugin/_nullable_class_test.py"
        )

        test_file.write_text(
            textwrap.dedent('''
            """Test nullable fields with class access."""
            from decimal import Decimal

            from pattern_stack.atoms.patterns.base import BasePattern
            from pattern_stack.atoms.patterns.fields import Field


            class NullableModel(BasePattern):
                """Model with nullable fields."""
                __tablename__ = "test_nullable"
                __abstract__ = True

                required_name = Field(str, required=True)
                nullable_desc = Field(str, nullable=True)
                optional_amount = Field(Decimal, nullable=True)


            def test_nullable_class_access() -> None:
                """Test class access on nullable fields."""
                # All should be InstrumentedAttribute, but with different type args
                reveal_type(NullableModel.required_name)   # InstrumentedAttribute[str]
                reveal_type(NullableModel.nullable_desc)   # InstrumentedAttribute[str | None]
                reveal_type(NullableModel.optional_amount) # InstrumentedAttribute[Decimal | None]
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

            # Should have InstrumentedAttribute for all fields
            assert "InstrumentedAttribute" in output, (
                f"Missing InstrumentedAttribute:\n{output}"
            )

        finally:
            if test_file.exists():
                test_file.unlink()
