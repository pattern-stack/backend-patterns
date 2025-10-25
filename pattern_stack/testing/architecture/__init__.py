"""Architecture validation tools for Pattern Stack applications.

This module provides tools to validate that code follows Atomic Architecture
principles and Pattern Stack conventions.

Key Features:
- Import dependency validation
- Layer hierarchy enforcement
- Cross-feature dependency detection
- Pytest integration for automated checks

Usage:
    from pattern_stack.testing.architecture import (
        AtomicArchitectureValidator,
        assert_follows_atomic_architecture
    )

    # In tests
    def test_architecture_compliance():
        assert_follows_atomic_architecture("path/to/file.py")

Note: The validator has been moved to pattern_stack.core.validator.
This module now provides backward compatibility imports.
"""

# Import from core to avoid self-referential deprecation warnings
from pattern_stack.core.validator import assert_follows_atomic_architecture

# Import the backward compatibility wrapper from local validator module
# This provides the old API (validate_imports) for existing code
from pattern_stack.testing.architecture.validator import (
    AtomicArchitectureValidator,
)

__all__ = [
    "AtomicArchitectureValidator",
    "assert_follows_atomic_architecture",
]
