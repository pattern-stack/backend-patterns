"""Constructor signature generation for Pattern Stack models.

This module generates proper __init__ signatures for Pattern classes
based on their Field definitions.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mypy.nodes import ARG_NAMED, ARG_NAMED_OPT, Argument, Var
from mypy.plugins.common import add_method_to_class
from mypy.types import AnyType, NoneType, Type, TypeOfAny, UnionType

from pattern_stack.mypy_plugin.transformer import FieldTransformer

if TYPE_CHECKING:
    from mypy.plugin import ClassDefContext

    from pattern_stack.mypy_plugin.plugin import PatternStackPlugin


class InitSignatureGenerator:
    """Generates __init__ method signatures for Pattern classes.

    This generator:
    1. Collects all fields from the class and its parents (MRO)
    2. Determines parameter types based on field metadata
    3. Handles required vs optional parameters
    4. Handles nullable fields (T | None)
    5. Generates and adds the __init__ method to the class
    """

    def __init__(self, ctx: ClassDefContext, plugin: PatternStackPlugin) -> None:
        """Initialize the generator.

        Args:
            ctx: Class definition context from mypy
            plugin: The PatternStackPlugin instance
        """
        self.ctx = ctx
        self.plugin = plugin
        self.api = ctx.api
        self.cls = ctx.cls
        self.info = ctx.cls.info

    def generate(self) -> None:
        """Generate and add the __init__ method signature.

        This is the main entry point that collects fields and creates
        the __init__ method.
        """
        # Collect all fields from this class and parents
        fields = self._collect_fields()

        # Build arguments for __init__
        arguments = self._build_arguments(fields)

        # Add the __init__ method to the class
        # Return type is None for __init__
        return_type = NoneType()

        add_method_to_class(
            self.api,
            self.cls,
            name="__init__",
            args=arguments,
            return_type=return_type,
        )

    def _collect_fields(self) -> dict[str, Var]:
        """Collect all fields from the class and its parent classes.

        Collects fields from:
        1. Current class (from self.info.names directly)
        2. Parent classes (from MRO)

        Child fields override parent fields of the same name.

        Returns:
            Dictionary mapping field name to Var node
        """
        fields: dict[str, Var] = {}

        # First, collect from parent classes (walk MRO in reverse order)
        for base in reversed(self.info.mro):
            # Skip the current class (we'll handle it separately)
            if base == self.info:
                continue

            # Skip object and other built-in classes
            if base.fullname == "builtins.object":
                continue

            # Skip SQLAlchemy base classes (they have their own fields like metadata)
            if base.fullname.startswith("sqlalchemy."):
                continue

            # Check each name in the base class
            for name, sym in base.names.items():
                # Skip special attributes and class-level metadata
                if name.startswith("_"):
                    continue

                # Skip known non-field class attributes and auto-managed fields
                if name in ("metadata", "registry", "id", "created_at", "updated_at"):
                    continue

                # Only process Var nodes that are Fields (have a type from transformer)
                # Only include vars with types (Field definitions get types from transformer)
                # Class constants like CONSTANT = "value" won't have a type set
                if (
                    sym.node is not None
                    and isinstance(sym.node, Var)
                    and sym.node.type is not None
                ):
                    fields[name] = sym.node

        # Then add current class fields (these override parent fields)
        for name, sym in self.info.names.items():
            # Skip special attributes
            if name.startswith("_"):
                continue

            # Skip known non-field class attributes and auto-managed fields
            if name in ("metadata", "registry", "id", "created_at", "updated_at"):
                continue

            # Only process Var nodes that are Fields (have a type from transformer)
            # Only include vars with types (Field definitions get types from transformer)
            # Class constants like CONSTANT = "value" won't have a type set
            # Skip all-caps names (conventional class constants)
            if (
                not name.isupper()
                and sym.node is not None
                and isinstance(sym.node, Var)
                and sym.node.type is not None
            ):
                fields[name] = sym.node

        return fields

    def _build_arguments(self, fields: dict[str, Var]) -> list[Argument]:
        """Build the argument list for __init__.

        Args:
            fields: Dictionary of field name to Var node

        Returns:
            List of Argument objects for the __init__ signature
        """
        arguments: list[Argument] = []

        # Separate required and optional fields
        required_fields: list[tuple[str, Var]] = []
        optional_fields: list[tuple[str, Var]] = []

        for name, var in fields.items():
            # Determine if field is required by checking the var's type
            is_required = self._is_required_field(name, var)

            if is_required:
                required_fields.append((name, var))
            else:
                optional_fields.append((name, var))

        # Add required fields first
        for name, var in required_fields:
            arg_type = self._get_argument_type(var)
            arguments.append(
                Argument(
                    variable=Var(name, arg_type),
                    type_annotation=arg_type,
                    initializer=None,
                    kind=ARG_NAMED,
                )
            )

        # Add optional fields (with defaults)
        for name, var in optional_fields:
            arg_type = self._get_argument_type(var)
            arguments.append(
                Argument(
                    variable=Var(name, arg_type),
                    type_annotation=arg_type,
                    initializer=None,  # Actual default value not needed for type checking
                    kind=ARG_NAMED_OPT,
                )
            )

        return arguments

    def _is_required_field(self, field_name: str, var: Var) -> bool:
        """Check if a field is required in the __init__ signature.

        A field is optional (not required) if:
        1. Its type is a Union containing None (nullable), OR
        2. It has a default= or server_default= argument

        Args:
            field_name: Name of the field
            var: Variable node for the field

        Returns:
            True if the field is required
        """
        # Check if field has a default value (stored by transformer)
        if self._field_has_default(field_name, var):
            return False

        var_type = var.type
        if var_type is not None:
            # If type contains None, it's nullable/optional
            if isinstance(var_type, UnionType):
                for item in var_type.items:
                    if isinstance(item, NoneType):
                        return False
            # Non-union types without None are required
            return True

        # Default to optional (safe fallback)
        return False

    def _field_has_default(self, field_name: str, var: Var) -> bool:
        """Check if a field has a default value by consulting metadata.

        Checks the current class and all parent classes in the MRO.

        Args:
            field_name: Name of the field
            var: Variable node for the field

        Returns:
            True if the field has a default value
        """
        # Check all classes in MRO for this field's default metadata
        for base in self.info.mro:
            plugin_meta = base.metadata.get("pattern_stack", {})
            defaults_list = plugin_meta.get(FieldTransformer.FIELD_DEFAULTS_KEY, [])
            if field_name in defaults_list:
                return True
        return False

    def _get_argument_type(self, var: Var) -> Type:
        """Get the type annotation for an __init__ argument.

        Args:
            var: Variable node for the field

        Returns:
            Type to use for the parameter
        """
        if var.type is not None:
            return var.type

        # Fallback to Any
        return AnyType(TypeOfAny.unannotated)
