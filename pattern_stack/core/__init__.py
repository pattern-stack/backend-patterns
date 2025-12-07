"""Core framework components for Pattern Stack.

This module provides the foundational components that enable Pattern Stack's
plugin architecture and domain management.
"""

from pattern_stack.core.exceptions import (
    ComponentNotFoundError,
    DomainConflictError,
    InvalidLayerError,
    LoaderError,
    RegistryError,
    ValidationError,
)
from pattern_stack.core.loader import AtomicLoader
from pattern_stack.core.reference_numbers import (
    ensure_pg_sequence,
    format_reference,
    next_pg_value,
    next_reference_number,
)
from pattern_stack.core.registry import DomainRegistry
from pattern_stack.core.types import (
    ComponentMetadata,
    DomainConfig,
    LayerType,
    ValidationResult,
)
from pattern_stack.core.layout import (
    FeatureInfo,
    LayoutConfig,
    ModelInfo,
    PatternStackLayout,
    ProjectLayout,
    detect_layout,
    register_layout,
)
from pattern_stack.core.validator import (
    ArchitectureValidator,
    assert_follows_atomic_architecture,
)

__all__ = [
    # Layout
    "detect_layout",
    "FeatureInfo",
    "LayoutConfig",
    "ModelInfo",
    "PatternStackLayout",
    "ProjectLayout",
    "register_layout",
    "ArchitectureValidator",
    "AtomicLoader",
    "ComponentMetadata",
    "ComponentNotFoundError",
    "DomainConfig",
    "DomainConflictError",
    "DomainRegistry",
    "InvalidLayerError",
    "LayerType",
    "LoaderError",
    "RegistryError",
    "ValidationError",
    "ValidationResult",
    "assert_follows_atomic_architecture",
    "ensure_pg_sequence",
    "format_reference",
    "next_pg_value",
    "next_reference_number",
]
