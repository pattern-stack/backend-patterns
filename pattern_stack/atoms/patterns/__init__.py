"""Pattern base classes for Pattern Stack framework.

This module provides base pattern classes that enable rapid development
through configuration-driven code generation and progressive enhancement.
"""

from pattern_stack.atoms.patterns.event import (
    EventPattern,
    InvalidStateTransitionError,
    StateTransitionHookError,
)
from pattern_stack.atoms.patterns.fields import Field

__all__ = [
    "EventPattern",
    "Field",
    "InvalidStateTransitionError",
    "StateTransitionHookError",
]
