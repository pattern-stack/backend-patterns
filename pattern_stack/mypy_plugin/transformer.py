"""Field transformer for Pattern Stack mypy plugin.

This module handles the transformation of Field[T] class variables
to properly-typed instance attributes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mypy.nodes import (
    AssignmentStmt,
    CallExpr,
    IndexExpr,
    MemberExpr,
    NameExpr,
    OpExpr,
    SymbolTableNode,
    TypeInfo,
    Var,
)
from mypy.types import (
    AnyType,
    Instance,
    LiteralType,
    NoneType,
    Type,
    TypeOfAny,
    UnionType,
)

from pattern_stack.mypy_plugin.validators import FieldValidator

if TYPE_CHECKING:
    from mypy.plugin import ClassDefContext

    from pattern_stack.mypy_plugin.plugin import PatternStackPlugin


# Fully qualified name of the Field class
FIELD_FULLNAME = "pattern_stack.atoms.patterns.fields.Field"

# Mapping of Python type names to their fully qualified names
TYPE_QUALNAMES = {
    "str": "builtins.str",
    "int": "builtins.int",
    "float": "builtins.float",
    "bool": "builtins.bool",
    "list": "builtins.list",
    "dict": "builtins.dict",
    "UUID": "uuid.UUID",
    "bytes": "builtins.bytes",
    "Decimal": "decimal.Decimal",
    "datetime": "datetime.datetime",
    "date": "datetime.date",
}


class FieldTransformer:
    """Transforms Field[T] class variables to T instance attributes.

    This transformer:
    1. Finds all Field(...) assignments in a class
    2. Extracts the type argument from Field(type, ...)
    3. Replaces the Field type with the inner type for instance access
    """

    def __init__(self, ctx: ClassDefContext, plugin: PatternStackPlugin) -> None:
        """Initialize the transformer.

        Args:
            ctx: Class definition context from mypy
            plugin: The PatternStackPlugin instance
        """
        self.ctx = ctx
        self.plugin = plugin
        self.api = ctx.api
        self.cls = ctx.cls
        self.info = ctx.cls.info

    # Class-level metadata key for storing field default info
    FIELD_DEFAULTS_KEY = "__pattern_field_has_defaults__"

    def transform(self) -> None:
        """Main transformation entry point.

        Processes all statements in the class body looking for
        Field assignments.
        """
        for stmt in self.cls.defs.body:
            if isinstance(stmt, AssignmentStmt):
                self._process_assignment(stmt)

    def _process_assignment(self, stmt: AssignmentStmt) -> None:
        """Process a single assignment statement.

        Args:
            stmt: Assignment statement to process
        """
        # Check if this is a Field(...) call
        if not isinstance(stmt.rvalue, CallExpr):
            return

        call = stmt.rvalue
        if not self._is_field_call(call):
            return

        # Get the field name from the assignment target
        if len(stmt.lvalues) != 1:
            return

        lvalue = stmt.lvalues[0]
        if not isinstance(lvalue, NameExpr):
            return

        field_name = lvalue.name

        # Validate the Field definition (Phase 5)
        validator = FieldValidator(self.ctx, field_name, call)
        validator.validate()

        # Extract the type from Field(type, ...)
        field_type = self._extract_field_type(call)
        if field_type is None:
            return

        # Check if field is nullable
        is_nullable = self._is_nullable_field(call)
        if is_nullable:
            field_type = UnionType([field_type, NoneType()])

        # Store whether the field has a default value
        has_default = self._has_default(call)
        if has_default:
            self._store_field_default(field_name)

        # Update the symbol table entry for this field
        self._update_field_type(field_name, field_type)

    def _is_field_call(self, call: CallExpr) -> bool:
        """Check if a call expression is Field(...).

        Args:
            call: Call expression to check

        Returns:
            True if this is a Field call
        """
        callee = call.callee

        if isinstance(callee, NameExpr):
            # Direct Field(...) call
            if callee.fullname == FIELD_FULLNAME:
                return True
            # Could be imported as different name
            if callee.name == "Field":
                # Check if it resolves to our Field class
                node = callee.node
                if node is not None and hasattr(node, "fullname"):
                    return node.fullname == FIELD_FULLNAME

        elif isinstance(callee, MemberExpr):
            # module.Field(...) call
            if callee.fullname == FIELD_FULLNAME:
                return True

        return False

    def _extract_field_type(self, call: CallExpr) -> Type | None:
        """Extract the type argument from Field(type, ...).

        Supports:
        - Simple types: Field(str, ...)
        - Member types: Field(uuid.UUID, ...)
        - Union types: Field(str | None, ...)
        - Generic types: Field(list[str], ...), Field(dict[str, Any], ...)
        - Literal types: Field(Literal["a", "b"], ...)

        Args:
            call: Field call expression

        Returns:
            The resolved Type, or None if unable to extract
        """
        if not call.args:
            return None

        # First argument is the type
        type_arg = call.args[0]

        # Handle NameExpr (e.g., Field(str, ...))
        if isinstance(type_arg, NameExpr):
            return self._resolve_type_name(type_arg)

        # Handle MemberExpr (e.g., Field(uuid.UUID, ...))
        if isinstance(type_arg, MemberExpr):
            return self._resolve_member_type(type_arg)

        # Handle OpExpr (e.g., Field(str | None, ...)) - union type with | syntax
        if isinstance(type_arg, OpExpr):
            return self._resolve_union_type(type_arg)

        # Handle IndexExpr (e.g., Field(list[str], ...), Field(Literal["a", "b"], ...))
        if isinstance(type_arg, IndexExpr):
            return self._resolve_generic_type(type_arg)

        # Fallback to Any
        return AnyType(TypeOfAny.unannotated)

    def _resolve_type_name(self, expr: NameExpr) -> Type | None:
        """Resolve a simple type name to a Type.

        Args:
            expr: Name expression like 'str', 'int', etc.

        Returns:
            Resolved Type or None
        """
        name = expr.name

        # Check our mapping first
        if name in TYPE_QUALNAMES:
            fullname = TYPE_QUALNAMES[name]
            try:
                sym = self.api.lookup_fully_qualified(fullname)
                if sym and sym.node and isinstance(sym.node, TypeInfo):
                    return Instance(sym.node, [])
            except KeyError:
                pass

        # Try to resolve via the expression's node
        if expr.node is not None:
            if isinstance(expr.node, TypeInfo):
                return Instance(expr.node, [])
            node_type = getattr(expr.node, "type", None)
            if node_type is not None and isinstance(node_type, Type):
                # Cast to satisfy mypy - we've verified it's a Type
                resolved: Type = node_type
                return resolved

        # Try lookup in current module
        try:
            maybe_sym = self.api.lookup_fully_qualified_or_none(f"builtins.{name}")
            if (
                maybe_sym is not None
                and maybe_sym.node is not None
                and isinstance(maybe_sym.node, TypeInfo)
            ):
                return Instance(maybe_sym.node, [])
        except (KeyError, AssertionError):
            pass

        return AnyType(TypeOfAny.unannotated)

    def _resolve_member_type(self, expr: MemberExpr) -> Type | None:
        """Resolve a member expression type like uuid.UUID.

        Args:
            expr: Member expression

        Returns:
            Resolved Type or None
        """
        if expr.fullname:
            try:
                sym = self.api.lookup_fully_qualified(expr.fullname)
                if sym and sym.node and isinstance(sym.node, TypeInfo):
                    return Instance(sym.node, [])
            except KeyError:
                pass

        return AnyType(TypeOfAny.unannotated)

    def _resolve_union_type(self, expr: OpExpr) -> Type | None:
        """Resolve a union type expression like str | None.

        Args:
            expr: OpExpr representing the union (e.g., str | None)

        Returns:
            UnionType with the resolved types, or None
        """
        # OpExpr with | operator represents union types in Python 3.10+
        if expr.op != "|":
            return AnyType(TypeOfAny.unannotated)

        # Recursively resolve left and right sides
        left_type = None
        right_type = None

        if isinstance(expr.left, NameExpr):
            left_type = self._resolve_type_name(expr.left)
        elif isinstance(expr.left, MemberExpr):
            left_type = self._resolve_member_type(expr.left)
        elif isinstance(expr.left, OpExpr):
            left_type = self._resolve_union_type(expr.left)
        elif isinstance(expr.left, IndexExpr):
            left_type = self._resolve_generic_type(expr.left)

        if isinstance(expr.right, NameExpr):
            right_type = self._resolve_type_name(expr.right)
        elif isinstance(expr.right, MemberExpr):
            right_type = self._resolve_member_type(expr.right)
        elif isinstance(expr.right, OpExpr):
            right_type = self._resolve_union_type(expr.right)
        elif isinstance(expr.right, IndexExpr):
            right_type = self._resolve_generic_type(expr.right)

        if left_type is None or right_type is None:
            return AnyType(TypeOfAny.unannotated)

        # Create union type - flatten if either side is already a union
        items = []
        if isinstance(left_type, UnionType):
            items.extend(left_type.items)
        else:
            items.append(left_type)

        if isinstance(right_type, UnionType):
            items.extend(right_type.items)
        else:
            items.append(right_type)

        return UnionType(items)

    def _resolve_generic_type(self, expr: IndexExpr) -> Type | None:
        """Resolve a generic type expression like list[str] or dict[str, Any].

        Args:
            expr: IndexExpr representing the generic type

        Returns:
            Instance with type arguments, or None
        """
        # Get the base type (e.g., list, dict, Literal)
        base = expr.base

        # Check for Literal type first (special form, not a regular type)
        if isinstance(base, NameExpr) and base.name == "Literal":
            return self._resolve_literal_type(expr)

        base_type = None

        if isinstance(base, NameExpr):
            base_type = self._resolve_type_name(base)
        elif isinstance(base, MemberExpr):
            base_type = self._resolve_member_type(base)

        if base_type is None or not isinstance(base_type, Instance):
            return AnyType(TypeOfAny.unannotated)

        # Get type arguments from the index
        # expr.index can be a single type or a TupleExpr for multiple args
        type_args: list[Type] = []

        # Import TupleExpr here to avoid circular imports
        from mypy.nodes import TupleExpr

        if isinstance(expr.index, TupleExpr):
            # Multiple type arguments like dict[str, int]
            for item in expr.index.items:
                arg_type = None
                if isinstance(item, NameExpr):
                    arg_type = self._resolve_type_name(item)
                elif isinstance(item, MemberExpr):
                    arg_type = self._resolve_member_type(item)
                elif isinstance(item, OpExpr):
                    arg_type = self._resolve_union_type(item)
                elif isinstance(item, IndexExpr):
                    arg_type = self._resolve_generic_type(item)

                if arg_type is not None:
                    type_args.append(arg_type)
                else:
                    type_args.append(AnyType(TypeOfAny.unannotated))
        else:
            # Single type argument like list[str]
            arg_type = None
            if isinstance(expr.index, NameExpr):
                arg_type = self._resolve_type_name(expr.index)
            elif isinstance(expr.index, MemberExpr):
                arg_type = self._resolve_member_type(expr.index)
            elif isinstance(expr.index, OpExpr):
                arg_type = self._resolve_union_type(expr.index)
            elif isinstance(expr.index, IndexExpr):
                arg_type = self._resolve_generic_type(expr.index)

            if arg_type is not None:
                type_args.append(arg_type)
            else:
                type_args.append(AnyType(TypeOfAny.unannotated))

        # Create Instance with type arguments
        return Instance(base_type.type, type_args)

    def _resolve_literal_type(self, expr: IndexExpr) -> Type | None:
        """Resolve a Literal type expression like Literal["a", "b"].

        Args:
            expr: IndexExpr representing Literal[values...]

        Returns:
            UnionType of LiteralType instances, or AnyType on failure
        """
        from mypy.nodes import IntExpr, StrExpr, TupleExpr

        # Get the literal values from the index
        items: list[Type] = []
        index = expr.index

        # Collect all value expressions
        value_exprs = list(index.items) if isinstance(index, TupleExpr) else [index]

        for val_expr in value_exprs:
            if isinstance(val_expr, StrExpr):
                # Look up builtins.str for the fallback type
                try:
                    str_sym = self.api.lookup_fully_qualified("builtins.str")
                    if str_sym and str_sym.node and isinstance(str_sym.node, TypeInfo):
                        str_instance = Instance(str_sym.node, [])
                        items.append(LiteralType(val_expr.value, str_instance))
                except KeyError:
                    return AnyType(TypeOfAny.unannotated)
            elif isinstance(val_expr, IntExpr):
                try:
                    int_sym = self.api.lookup_fully_qualified("builtins.int")
                    if int_sym and int_sym.node and isinstance(int_sym.node, TypeInfo):
                        int_instance = Instance(int_sym.node, [])
                        items.append(LiteralType(val_expr.value, int_instance))
                except KeyError:
                    return AnyType(TypeOfAny.unannotated)
            elif isinstance(val_expr, NameExpr) and val_expr.name in ("True", "False"):
                try:
                    bool_sym = self.api.lookup_fully_qualified("builtins.bool")
                    if (
                        bool_sym
                        and bool_sym.node
                        and isinstance(bool_sym.node, TypeInfo)
                    ):
                        bool_instance = Instance(bool_sym.node, [])
                        items.append(
                            LiteralType(val_expr.name == "True", bool_instance)
                        )
                except KeyError:
                    return AnyType(TypeOfAny.unannotated)

        if not items:
            return AnyType(TypeOfAny.unannotated)

        if len(items) == 1:
            return items[0]

        return UnionType(items)

    def _has_default(self, call: CallExpr) -> bool:
        """Check if a Field call has a default= or server_default= argument.

        Args:
            call: Field call expression

        Returns:
            True if the field has a default value
        """
        for arg_name in call.arg_names:
            if arg_name in ("default", "server_default"):
                return True
        return False

    def _store_field_default(self, field_name: str) -> None:
        """Store that a field has a default value in the class metadata.

        Uses TypeInfo.metadata to pass info from transformer to init_hook.

        Args:
            field_name: Name of the field that has a default
        """
        plugin_key = "pattern_stack"
        if plugin_key not in self.info.metadata:
            self.info.metadata[plugin_key] = {}
        metadata = self.info.metadata[plugin_key]
        if self.FIELD_DEFAULTS_KEY not in metadata:
            metadata[self.FIELD_DEFAULTS_KEY] = []
        defaults_list: list[str] = metadata[self.FIELD_DEFAULTS_KEY]
        if field_name not in defaults_list:
            defaults_list.append(field_name)

    def _is_nullable_field(self, call: CallExpr) -> bool:
        """Determine if a Field is nullable.

        Checks for:
        - nullable=True keyword argument
        - required=False (implies nullable unless explicitly set)

        Args:
            call: Field call expression

        Returns:
            True if the field is nullable
        """
        # Default: nullable unless required
        has_required = False
        required_value = False
        has_nullable = False
        nullable_value = True

        for i, arg_name in enumerate(call.arg_names):
            if arg_name == "required":
                has_required = True
                # Try to get the boolean value
                arg = call.args[i]
                if isinstance(arg, NameExpr):
                    if arg.name == "True":
                        required_value = True
                    elif arg.name == "False":
                        required_value = False

            elif arg_name == "nullable":
                has_nullable = True
                arg = call.args[i]
                if isinstance(arg, NameExpr):
                    if arg.name == "True":
                        nullable_value = True
                    elif arg.name == "False":
                        nullable_value = False

        # Explicit nullable takes precedence
        if has_nullable:
            return nullable_value

        # Otherwise, required=True means not nullable
        # Default is nullable (matching Field's default behavior)
        return not (has_required and required_value)

    def _update_field_type(self, name: str, field_type: Type) -> None:
        """Update the type of a field in the symbol table.

        Args:
            name: Field name
            field_type: New type to assign
        """
        # Check if the field exists in the class's symbol table
        if name in self.info.names:
            sym = self.info.names[name]
            if sym.node is not None and isinstance(sym.node, Var):
                # Update the variable's type
                sym.node.type = field_type
        else:
            # Create a new symbol table entry
            var = Var(name, field_type)
            var.info = self.info
            var._fullname = f"{self.info.fullname}.{name}"
            var.is_initialized_in_class = True
            self.info.names[name] = SymbolTableNode(kind=0, node=var)  # GDEF = 0
