"""Field validation logic for Pattern Stack mypy plugin.

This module provides validation functions that detect common Field usage errors
and generate helpful, Pattern Stack-specific error messages.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mypy.nodes import (
    CallExpr,
    IntExpr,
    ListExpr,
    NameExpr,
    StrExpr,
)

if TYPE_CHECKING:
    from mypy.plugin import ClassDefContext


class FieldValidator:
    """Validates Field definitions and reports helpful errors.

    This validator checks for:
    1. Invalid type arguments (e.g., Field("str") instead of Field(str))
    2. Conflicting options (e.g., required=True with nullable=True)
    3. Type mismatches in choices
    4. Type mismatches in default values
    """

    def __init__(self, ctx: ClassDefContext, field_name: str, call: CallExpr) -> None:
        """Initialize the validator.

        Args:
            ctx: Class definition context from mypy
            field_name: Name of the field being validated
            call: The Field(...) call expression
        """
        self.ctx = ctx
        self.api = ctx.api
        self.field_name = field_name
        self.call = call

    def validate(self) -> None:
        """Run all validation checks on the Field definition."""
        self._validate_type_argument()
        self._validate_conflicting_options()
        self._validate_choices_type()
        # Note: default value type validation is handled by mypy's type system

    def _validate_type_argument(self) -> None:
        """Validate that the type argument is actually a type, not a string.

        Detects: Field("str") instead of Field(str)
        """
        if not self.call.args:
            return

        type_arg = self.call.args[0]

        # Check if it's a string literal
        if isinstance(type_arg, StrExpr):
            type_name = type_arg.value
            self.api.fail(
                f'Field "{self.field_name}" uses string "{type_name}" as type. '
                f"Use the actual type: Field({type_name}, ...). "
                f"Pattern Stack Fields expect a type object, not a string",
                self.call,
            )

    def _validate_conflicting_options(self) -> None:
        """Validate that Field options don't conflict.

        Detects:
        - required=True with nullable=True (contradictory)
        - required=True with default (confusing - field has default so not really required)
        """
        # Extract argument values
        required_value = self._get_bool_arg("required")
        nullable_value = self._get_bool_arg("nullable")
        has_default = self._has_arg("default")

        # Check for required=True with nullable=True
        if required_value is True and nullable_value is True:
            self.api.fail(
                f'Field "{self.field_name}" has conflicting options: '
                f"required=True and nullable=True. "
                f"A required field cannot be nullable. Use either required=True "
                f"or nullable=True, not both",
                self.call,
            )

        # Check for required=True with default
        # Note: This is a code smell but not necessarily an error
        # We could add a warning mechanism in the future
        if required_value is True and has_default:
            # For now, we don't report this as mypy doesn't have a warning level
            # This could be added to ctx.api.fail() with a prefix like "Warning:"
            pass

    def _validate_choices_type(self) -> None:
        """Validate that choices match the field type.

        Detects: Field(str, choices=[1, 2, 3])
        """
        # Get the field type
        if not self.call.args:
            return

        type_arg = self.call.args[0]
        type_name = None

        if isinstance(type_arg, NameExpr):
            type_name = type_arg.name

        # Get the choices argument
        choices_expr = self._get_list_arg("choices")
        if choices_expr is None or type_name is None:
            return

        # Check if choices are of the right type
        if not choices_expr.items:
            return

        # Determine expected type from first choice
        first_choice = choices_expr.items[0]
        choice_type = None

        if isinstance(first_choice, StrExpr):
            choice_type = "str"
        elif isinstance(first_choice, IntExpr):
            choice_type = "int"
        # Could add more types (bool, float, etc.)

        # If we detected a mismatch
        if choice_type and choice_type != type_name:
            self.api.fail(
                f'Field "{self.field_name}" has type {type_name} but choices are {choice_type}. '
                f"Choices should match the field type. "
                f"Use Field({type_name}, choices=[{type_name} values...])",
                self.call,
            )

    def _get_bool_arg(self, arg_name: str) -> bool | None:
        """Extract a boolean argument value from the Field call.

        Args:
            arg_name: Name of the argument to extract

        Returns:
            True, False, or None if not present or not a boolean literal
        """
        for i, name in enumerate(self.call.arg_names):
            if name == arg_name:
                arg = self.call.args[i]
                if isinstance(arg, NameExpr):
                    if arg.name == "True":
                        return True
                    if arg.name == "False":
                        return False
        return None

    def _has_arg(self, arg_name: str) -> bool:
        """Check if an argument is present in the Field call.

        Args:
            arg_name: Name of the argument to check

        Returns:
            True if the argument is present
        """
        return arg_name in self.call.arg_names

    def _get_list_arg(self, arg_name: str) -> ListExpr | None:
        """Extract a list argument from the Field call.

        Args:
            arg_name: Name of the argument to extract

        Returns:
            ListExpr if present, None otherwise
        """
        for i, name in enumerate(self.call.arg_names):
            if name == arg_name:
                arg = self.call.args[i]
                if isinstance(arg, ListExpr):
                    return arg
        return None
