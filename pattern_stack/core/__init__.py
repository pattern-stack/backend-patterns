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
from pattern_stack.core.registry import DomainRegistry
from pattern_stack.core.types import (
    ComponentMetadata,
    DomainConfig,
    LayerType,
    ValidationResult,
)
from pattern_stack.core.validator import (
    ArchitectureValidator,
    assert_follows_atomic_architecture,
)

__all__ = [
    # Core components
    "ArchitectureValidator",
    "AtomicLoader",
    # Types
    "ComponentMetadata",
    # Exceptions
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
]
