"""Testing utilities for Pattern Stack patterns.

This module provides testing base classes and utilities for testing
patterns without SQLAlchemy mapper conflicts.
"""

import uuid
from typing import Any, ClassVar, cast

from pattern_stack.atoms.patterns import BasePattern, DBPattern


def pattern_factory(
    pattern_class_name: str, base_class: type[BasePattern] | None = None, **attrs: Any
) -> type[BasePattern]:
    """Create a test pattern class with a unique table name.

    This factory creates pattern classes for testing with unique table names
    to avoid SQLAlchemy mapper conflicts when tests are re-run.

    Args:
        pattern_class_name: The name of the pattern class
        base_class: Base class to use (defaults to DBPattern for backward compatibility)
        **attrs: Class attributes to add to the pattern

    Returns:
        A new pattern class inheriting from BasePattern

    Example:
        def test_my_pattern():
            TestPattern = pattern_factory(
                "TestPattern",
                __tablename__="test_patterns",
                name=Field(str, required=True)
            )
            instance = TestPattern(name="test")
    """
    # Default to DBPattern for backward compatibility
    actual_base_class: type[BasePattern]
    if base_class is None:
        actual_base_class = cast("type[BasePattern]", DBPattern)
    else:
        actual_base_class = base_class

    # Only set table name if using a database pattern
    if issubclass(actual_base_class, DBPattern):  # type: ignore[unreachable]
        # Mark as concrete (not abstract)
        attrs["__abstract__"] = False  # type: ignore[unreachable]

        # Generate a unique table name if not provided
        if "__tablename__" not in attrs:
            attrs["__tablename__"] = (
                f"test_{pattern_class_name.lower()}_{uuid.uuid4().hex[:8]}"
            )
        elif not attrs["__tablename__"].endswith("_"):
            # Append unique suffix to provided table name
            attrs["__tablename__"] = f"{attrs['__tablename__']}_{uuid.uuid4().hex[:8]}"

    # Ensure validate method exists
    if "validate" not in attrs:

        def validate(self: Any) -> None:
            """Default validate implementation for test patterns."""

        attrs["validate"] = validate

    # Create the class dynamically with a unique name to avoid mapper conflicts
    # Append a unique suffix to the class name to ensure no conflicts
    unique_class_name = f"{pattern_class_name}_{uuid.uuid4().hex[:8]}"
    return type(unique_class_name, (actual_base_class,), attrs)


class TestPatternMixin:
    """Mixin for test patterns to ensure unique table names.

    This mixin automatically generates unique table names for test patterns
    to avoid SQLAlchemy mapper conflicts.
    """

    _test_id: ClassVar[str] = uuid.uuid4().hex[:8]

    @classmethod
    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Ensure unique table name when subclassed."""
        super().__init_subclass__(**kwargs)

        # Only modify table name if it's set and doesn't have our suffix
        if hasattr(cls, "__tablename__") and not cls.__dict__.get(
            "__abstract__", False
        ):
            table_name = cls.__tablename__
            # Check if it already has a unique suffix (8 hex chars)
            if not (
                len(table_name) > 9
                and table_name[-9] == "_"
                and all(c in "0123456789abcdef" for c in table_name[-8:])
            ):
                # Add unique suffix
                cls.__tablename__ = f"{table_name}_{cls._test_id}"
