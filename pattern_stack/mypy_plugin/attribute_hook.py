"""Attribute access hook for Pattern Stack mypy plugin.

This module handles attribute access resolution to return different types based
on whether the attribute is accessed on the class or on an instance:

- Class access: Model.field -> InstrumentedAttribute[T] (for SQLAlchemy queries)
- Instance access: instance.field -> T (actual field value)
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mypy.nodes import MemberExpr, NameExpr, Var
from mypy.types import Type, TypeType, get_proper_type

if TYPE_CHECKING:
    from mypy.plugin import AttributeContext


def resolve_pattern_attribute(ctx: AttributeContext) -> Type:
    """Resolve attribute access on Pattern classes.

    This function is called by mypy when accessing attributes on Pattern classes.
    It determines whether the access is on the class or instance and returns
    the appropriate type.

    Args:
        ctx: Attribute access context from mypy

    Returns:
        The resolved type for the attribute access
    """
    # Get the type being accessed (could be class or instance)
    context_type = get_proper_type(ctx.type)

    # Check if this is class-level access
    if isinstance(context_type, TypeType):
        # Class access: Model.field
        # Return InstrumentedAttribute[T] for SQLAlchemy queries
        return _get_instrumented_attribute_type(ctx, context_type)

    # Instance access: instance.field
    # The transformer already handles this by setting the Var type to T
    # So we can return the default type
    return ctx.default_attr_type


def _get_instrumented_attribute_type(
    ctx: AttributeContext, context_type: TypeType
) -> Type:
    """Get InstrumentedAttribute[T] type for class-level field access.

    Args:
        ctx: Attribute access context
        context_type: The TypeType representing the class being accessed

    Returns:
        Instance of InstrumentedAttribute[T] where T is the field's inner type
    """
    # Get the attribute name from the context node
    # ctx.context can be MemberExpr or NameExpr
    attr_name: str | None = None
    if isinstance(ctx.context, (MemberExpr, NameExpr)):
        attr_name = ctx.context.name

    if attr_name is None:
        return ctx.default_attr_type

    # Get the class's TypeInfo from the TypeType
    # context_type.item is already a TypeInfo (Type[SomeClass].item -> SomeClass TypeInfo)
    class_type_info = context_type.item

    # Look up the field in the class
    # Type checkers don't understand that .item is TypeInfo, use type: ignore
    if attr_name not in class_type_info.names:  # type: ignore[attr-defined]
        return ctx.default_attr_type

    sym = class_type_info.names[attr_name]  # type: ignore[attr-defined]
    if sym.node is None or not isinstance(sym.node, Var):
        return ctx.default_attr_type

    # Get the field's type (this is T, set by the transformer)
    field_type = sym.node.type
    if field_type is None:
        return ctx.default_attr_type

    # Use named_generic_type to get InstrumentedAttribute
    # This is the preferred way in AttributeContext
    try:
        return ctx.api.named_generic_type(
            "sqlalchemy.orm.attributes.InstrumentedAttribute",
            [field_type],  # Type argument is the field's type
        )

    except (KeyError, AssertionError):
        # Fallback if InstrumentedAttribute lookup fails
        return ctx.default_attr_type
