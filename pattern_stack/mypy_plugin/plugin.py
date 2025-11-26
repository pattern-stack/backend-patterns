"""Main Pattern Stack mypy plugin implementation.

This module contains the PatternStackPlugin class that hooks into mypy's
type checking process to transform Field definitions.
"""

from collections.abc import Callable

from mypy.nodes import TypeInfo
from mypy.options import Options
from mypy.plugin import (
    AttributeContext,
    ClassDefContext,
    Plugin,
)
from mypy.types import Type

from pattern_stack.mypy_plugin.attribute_hook import resolve_pattern_attribute
from pattern_stack.mypy_plugin.init_hook import InitSignatureGenerator
from pattern_stack.mypy_plugin.transformer import FieldTransformer

# Base pattern classes that trigger field transformation
PATTERN_BASE_CLASSES = frozenset(
    {
        "pattern_stack.atoms.patterns.base.BasePattern",
        "pattern_stack.atoms.patterns.catalog.CatalogPattern",
        "pattern_stack.atoms.patterns.actor.ActorPattern",
        "pattern_stack.atoms.patterns.event.EventPattern",
        "pattern_stack.atoms.patterns.categorical.CategoricalPattern",
        "pattern_stack.atoms.patterns.relational.RelationalPattern",
    }
)


class PatternStackPlugin(Plugin):
    """Mypy plugin for Pattern Stack Field abstraction.

    This plugin:
    1. Transforms Field[T] class attributes to T instance attributes
    2. Generates proper __init__ signatures
    3. Returns InstrumentedAttribute[T] for class-level access (queries)
    """

    def __init__(self, options: Options) -> None:
        super().__init__(options)
        # Cache for processed classes to avoid reprocessing
        self._processed_classes: set[str] = set()

    def get_base_class_hook(
        self, fullname: str
    ) -> Callable[[ClassDefContext], None] | None:
        """Hook into classes inheriting from Pattern base classes.

        This handles both direct and indirect inheritance:
        - Direct: class Product(BasePattern)
        - Indirect: class ExtendedProduct(Product) where Product inherits from BasePattern

        Args:
            fullname: Fully qualified name of the base class

        Returns:
            Callback to transform the class, or None if not a Pattern
        """
        # Direct Pattern base class
        if fullname in PATTERN_BASE_CLASSES:
            return self._transform_pattern_class

        # Check if the base class itself inherits from a Pattern base
        # This handles indirect inheritance chains
        try:
            sym = self.lookup_fully_qualified(fullname)
            if sym and sym.node and isinstance(sym.node, TypeInfo):
                base_info = sym.node
                # Check if any class in MRO is a Pattern base
                for ancestor in base_info.mro:
                    if ancestor.fullname in PATTERN_BASE_CLASSES:
                        return self._transform_pattern_class
        except (KeyError, AssertionError):
            # Class not yet fully analyzed, skip
            pass

        return None

    def get_attribute_hook(
        self, fullname: str
    ) -> Callable[[AttributeContext], Type] | None:
        """Hook into attribute access on Pattern classes.

        This enables returning different types for:
        - Class access: Model.field -> InstrumentedAttribute[T]
        - Instance access: model.field -> T

        Args:
            fullname: Fully qualified name of the attribute

        Returns:
            Callback to resolve attribute type, or None
        """
        # Check if the attribute's class is a Pattern class
        # fullname format: "module.path.ClassName.attribute_name"
        parts = fullname.rsplit(".", 1)
        if len(parts) != 2:
            return None

        class_fullname = parts[0]

        # Check if this class is in our processed classes
        # or if it's a known Pattern base class
        if (
            class_fullname in self._processed_classes
            or class_fullname in PATTERN_BASE_CLASSES
        ):
            return resolve_pattern_attribute

        return None

    def _transform_pattern_class(self, ctx: ClassDefContext) -> None:
        """Transform Field[T] attributes to T on instances.

        This is called when mypy processes a class that inherits from
        a Pattern base class.

        Args:
            ctx: Class definition context from mypy
        """
        fullname = ctx.cls.fullname

        # Avoid reprocessing
        if fullname in self._processed_classes:
            return
        self._processed_classes.add(fullname)

        # Apply field transformation
        transformer = FieldTransformer(ctx, self)
        transformer.transform()

        # Generate __init__ signature
        init_generator = InitSignatureGenerator(ctx, self)
        init_generator.generate()

    def _is_pattern_class(self, info: TypeInfo) -> bool:
        """Check if a TypeInfo represents a Pattern class.

        Args:
            info: TypeInfo to check

        Returns:
            True if this is a Pattern class
        """
        if info.fullname in PATTERN_BASE_CLASSES:
            return True

        # Check MRO for Pattern base classes
        return any(base.fullname in PATTERN_BASE_CLASSES for base in info.mro)
