"""Tests for field defaults functionality in Pattern configuration (BE-59).

This test module verifies that field defaults can be specified in the Pattern
configuration and are correctly applied during instance initialization.
"""

from datetime import UTC, datetime
from typing import Any, ClassVar

import pytest
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import ActorPattern, BasePattern, EventPattern


class TestFieldDefaults:
    """Test basic field defaults functionality."""

    def test_simple_field_defaults(self):
        """Test that simple field defaults are applied."""

        class TestPattern(BasePattern):
            __tablename__ = "test_simple_defaults"

            class Pattern:
                entity = "test"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "status": "draft",
                    "priority": 5,
                }

            status: Mapped[str] = mapped_column(String(50))
            priority: Mapped[int] = mapped_column(default=0)
            name: Mapped[str] = mapped_column(String(100))

        # Create instance without specifying defaults
        obj = TestPattern(name="test1")
        assert obj.status == "draft"
        assert obj.priority == 5
        assert obj.name == "test1"

        # Create instance overriding one default
        obj2 = TestPattern(name="test2", status="active")
        assert obj2.status == "active"  # Override works
        assert obj2.priority == 5  # Other default still applied
        assert obj2.name == "test2"

        # Create instance overriding all defaults
        obj3 = TestPattern(name="test3", status="complete", priority=10)
        assert obj3.status == "complete"
        assert obj3.priority == 10
        assert obj3.name == "test3"

    def test_callable_field_defaults(self):
        """Test that callable defaults are evaluated at instance creation."""
        call_count = 0

        def get_default_value():
            nonlocal call_count
            call_count += 1
            return f"value_{call_count}"

        class TestPattern(BasePattern):
            __tablename__ = "test_callable_defaults"

            class Pattern:
                entity = "test"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "generated": get_default_value,
                    "static": "static_value",
                }

            generated: Mapped[str] = mapped_column(String(50))
            static: Mapped[str] = mapped_column(String(50))

        # Each instance should get a new value from the callable
        obj1 = TestPattern()
        assert obj1.generated == "value_1"
        assert obj1.static == "static_value"

        obj2 = TestPattern()
        assert obj2.generated == "value_2"
        assert obj2.static == "static_value"

        # Explicit value overrides callable
        obj3 = TestPattern(generated="custom")
        assert obj3.generated == "custom"
        assert call_count == 2  # Callable not called for obj3

    def test_lambda_field_defaults(self):
        """Test that lambda defaults work correctly."""
        import uuid

        class TestPattern(BasePattern):
            __tablename__ = "test_lambda_defaults"

            class Pattern:
                entity = "test"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "code": lambda: str(uuid.uuid4())[:8],
                    "timestamp": lambda: datetime.now(UTC).isoformat(),
                }

            code: Mapped[str] = mapped_column(String(8))
            timestamp: Mapped[str] = mapped_column(String(50))

        obj1 = TestPattern()
        obj2 = TestPattern()

        # Each instance should get unique values
        assert obj1.code != obj2.code
        assert obj1.timestamp != obj2.timestamp
        assert len(obj1.code) == 8
        assert len(obj2.code) == 8


class TestFieldDefaultsInheritance:
    """Test field defaults with pattern inheritance."""

    def test_inheritance_with_override(self):
        """Test that child class field_defaults override parent defaults."""

        class ParentPattern(ActorPattern):
            __tablename__ = "test_parent_defaults"
            __abstract__ = True  # Make it abstract to avoid table inheritance issues

            class Pattern:
                entity = "parent"
                reference_prefix = "PAR"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "base",
                    "status": "pending",
                }

            status: Mapped[str] = mapped_column(String(50), nullable=True)

        class ChildPattern(ParentPattern):
            __tablename__ = "test_child_defaults"
            __abstract__ = False  # Make it concrete

            class Pattern:
                entity = "child"
                reference_prefix = "CHD"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "special",  # Override parent
                    "priority": 10,  # New default
                }

            priority: Mapped[int] = mapped_column(default=0, nullable=True)

        # Can't instantiate abstract parent, so just test child
        # Child pattern merges and overrides
        child = ChildPattern(display_name="child")

        assert child.actor_type == "special"  # Overridden
        assert child.status == "pending"  # Inherited
        assert child.priority == 10  # New default

    def test_inheritance_without_override(self):
        """Test that patterns inherit parent defaults when not overriding."""

        class BaseActor(ActorPattern):
            __tablename__ = "test_base_actor"
            __abstract__ = True

            class Pattern:
                entity = "base_actor"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "organization",
                }

        class DerivedActor(BaseActor):
            __tablename__ = "test_derived_actor"
            __abstract__ = False

            class Pattern:
                entity = "derived_actor"
                # No field_defaults specified

        # Derived should inherit base defaults
        obj = DerivedActor(display_name="test")
        assert obj.actor_type == "organization"

    def test_multiple_inheritance_levels(self):
        """Test field defaults across multiple inheritance levels."""

        class Level1(ActorPattern):
            __tablename__ = "test_level1"
            __abstract__ = True

            class Pattern:
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "level1",
                    "field1": "val1",
                }

            field1: Mapped[str] = mapped_column(String(50), nullable=True)

        class Level2(Level1):
            __tablename__ = "test_level2"
            __abstract__ = True

            class Pattern:
                field_defaults: ClassVar[dict[str, Any]] = {
                    "field1": "val2",
                    "field2": "val2",
                }

            field2: Mapped[str] = mapped_column(String(50), nullable=True)

        class Level3(Level2):
            __tablename__ = "test_level3"
            __abstract__ = False

            class Pattern:
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "level3",
                    "field3": "val3",
                }

            field3: Mapped[str] = mapped_column(String(50), nullable=True)

        # Level3 should have merged defaults from all levels
        obj = Level3(display_name="test")
        assert obj.actor_type == "level3"  # Overridden at level3
        assert obj.field1 == "val2"  # Overridden at level2
        assert obj.field2 == "val2"  # From level2
        assert obj.field3 == "val3"  # From level3

    def test_parent_class_field_defaults(self):
        """Test field defaults that reference fields from parent classes."""

        class ParentWithFields(BasePattern):
            __tablename__ = "test_parent_with_fields"
            __abstract__ = True

            parent_field: Mapped[str] = mapped_column(String(50), nullable=True)
            shared_field: Mapped[str] = mapped_column(String(50), nullable=True)

        class ChildWithDefaults(ParentWithFields):
            __tablename__ = "test_child_with_defaults"
            __abstract__ = False

            class Pattern:
                entity = "test_child"
                # Reference both parent and child fields in defaults
                field_defaults: ClassVar[dict[str, Any]] = {
                    "parent_field": "from_child_defaults",  # Field exists on parent
                    "shared_field": "shared_value",  # Field exists on parent
                    "child_field": "child_value",  # Field exists on child
                }

            child_field: Mapped[str] = mapped_column(String(50), nullable=True)

        # Test that defaults work for both parent and child fields
        obj = ChildWithDefaults()
        assert obj.parent_field == "from_child_defaults"
        assert obj.shared_field == "shared_value"
        assert obj.child_field == "child_value"

        # Test overriding works for inherited fields too
        obj2 = ChildWithDefaults(parent_field="overridden")
        assert obj2.parent_field == "overridden"  # Override works
        assert obj2.shared_field == "shared_value"  # Other defaults still applied
        assert obj2.child_field == "child_value"


class TestFieldDefaultsWithExistingPatterns:
    """Test field defaults with existing pattern types."""

    def test_actor_pattern_defaults(self):
        """Test field defaults with ActorPattern."""

        class Organization(ActorPattern):
            __tablename__ = "test_organizations"

            class Pattern:
                entity = "organization"
                reference_prefix = "ORG"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "organization",
                    "is_active": True,
                }

            is_active: Mapped[bool] = mapped_column(default=False, nullable=True)

        org = Organization(display_name="Test Org")
        assert org.actor_type == "organization"
        assert org.is_active is True
        assert org.display_name == "Test Org"

    def test_event_pattern_defaults(self):
        """Test field defaults work alongside EventPattern's state handling."""

        class Task(EventPattern):
            __tablename__ = "test_tasks"

            class Pattern:
                entity = "task"
                reference_prefix = "TSK"
                initial_state = "pending"
                states: ClassVar[dict[str, list[str]]] = {
                    "pending": ["in_progress", "cancelled"],
                    "in_progress": ["completed", "blocked"],
                    "completed": [],
                    "cancelled": [],
                    "blocked": ["in_progress", "cancelled"],
                }
                field_defaults: ClassVar[dict[str, Any]] = {
                    "priority": "normal",
                    "estimated_hours": 1,
                }

            priority: Mapped[str] = mapped_column(String(20), nullable=True)
            estimated_hours: Mapped[int] = mapped_column(nullable=True)

        task = Task()
        assert task.state == "pending"  # From initial_state
        assert task.priority == "normal"  # From field_defaults
        assert task.estimated_hours == 1  # From field_defaults

        # Override defaults
        task2 = Task(state="in_progress", priority="high")
        assert task2.state == "in_progress"
        assert task2.priority == "high"
        assert task2.estimated_hours == 1  # Default still applied


class TestFieldDefaultsValidation:
    """Test validation of field_defaults configuration."""

    def test_invalid_field_defaults_type(self):
        """Test that non-dict field_defaults raises an error."""
        with pytest.raises(ValueError, match="field_defaults must be a dictionary"):

            class InvalidPattern(BasePattern):
                __tablename__ = "test_invalid_defaults"

                class Pattern:
                    entity = "invalid"
                    field_defaults: ClassVar[list[str]] = [
                        "not",
                        "a",
                        "dict",
                    ]  # Invalid type

    def test_unknown_field_warning(self, caplog):
        """Test that unknown field names generate a warning."""

        class PatternWithUnknownField(BasePattern):
            __tablename__ = "test_unknown_field"

            class Pattern:
                entity = "test"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "valid_field": "value",
                    "unknown_field": "value",  # This field doesn't exist
                }

            valid_field: Mapped[str] = mapped_column(String(50), nullable=True)

        # Check that a warning was logged
        # Note: The validation happens during class creation, not instantiation
        assert "unknown field 'unknown_field'" in caplog.text.lower()

    def test_field_defaults_with_none_value(self):
        """Test that None can be used as a default value."""

        class PatternWithNoneDefault(BasePattern):
            __tablename__ = "test_none_defaults"

            class Pattern:
                entity = "test"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "optional_field": None,
                    "required_field": "value",
                }

            optional_field: Mapped[str | None] = mapped_column(
                String(50), nullable=True
            )
            required_field: Mapped[str] = mapped_column(String(50))

        obj = PatternWithNoneDefault()
        assert obj.optional_field is None
        assert obj.required_field == "value"


class TestFieldDefaultsIntegration:
    """Test field defaults in real-world scenarios."""

    def test_finance_tracker_patterns(self):
        """Test field defaults for finance tracker patterns."""

        class Household(ActorPattern):
            __tablename__ = "test_households_defaults"

            class Pattern:
                entity = "household"
                reference_prefix = "HH"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "organization",
                }

        class FinanceUser(ActorPattern):
            __tablename__ = "test_finance_users_defaults"

            class Pattern:
                entity = "finance_user"
                reference_prefix = "USR"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "user",
                }

        class Account(ActorPattern):
            __tablename__ = "test_accounts_defaults"

            class Pattern:
                entity = "account"
                reference_prefix = "ACCT"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "actor_type": "account",
                }

        # Test that each pattern gets the correct actor_type
        household = Household(display_name="Test Household")
        assert household.actor_type == "organization"

        user = FinanceUser(display_name="Test User")
        assert user.actor_type == "user"

        account = Account(display_name="Test Account")
        assert account.actor_type == "account"

    def test_no_interference_with_column_defaults(self):
        """Test that field_defaults don't interfere with SQLAlchemy column defaults."""

        class PatternWithBothDefaults(BasePattern):
            __tablename__ = "test_both_defaults"

            class Pattern:
                entity = "test"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "pattern_default": "from_pattern",
                    # Not setting column_default here
                }

            pattern_default: Mapped[str] = mapped_column(String(50))
            column_default: Mapped[str] = mapped_column(
                String(50), default="from_column"
            )

        obj = PatternWithBothDefaults()
        assert obj.pattern_default == "from_pattern"
        # SQLAlchemy column defaults are applied lazily, so it may be None until saved
        # This is expected behavior - Pattern.field_defaults apply immediately,
        # while SQLAlchemy column defaults apply on flush/commit
        assert obj.column_default in [None, "from_column"]

    def test_complex_default_scenario(self):
        """Test a complex scenario with multiple default sources."""
        from decimal import Decimal

        class Product(EventPattern):
            __tablename__ = "test_products_complex"

            class Pattern:
                entity = "product"
                reference_prefix = "PROD"
                initial_state = "draft"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "quantity": 0,
                    "price": lambda: Decimal("9.99"),
                    "is_featured": False,
                }

            quantity: Mapped[int] = mapped_column()
            price: Mapped[Decimal] = mapped_column()
            is_featured: Mapped[bool] = mapped_column(default=True)  # Column default
            name: Mapped[str] = mapped_column(String(100), nullable=True)

        # Test all defaults applied correctly
        product = Product(name="Test Product")
        assert product.state == "draft"  # EventPattern's initial_state
        assert product.quantity == 0  # field_defaults
        assert product.price == Decimal("9.99")  # field_defaults callable
        assert product.is_featured is False  # field_defaults overrides column default
        assert product.name == "Test Product"  # Explicit value
