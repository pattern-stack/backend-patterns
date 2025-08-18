"""Pattern base classes for Pattern Stack framework.

This module provides base pattern classes that enable rapid development
through configuration-driven code generation and progressive enhancement.
"""

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.event import (
    EventPattern,
    InvalidStateTransitionError,
    StateTransitionHookError,
)
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.patterns.sequences import Sequence, get_next_sequence

__all__ = [
    "BasePattern",
    "EventPattern",
    "Field",
    "InvalidStateTransitionError",
    "Sequence",
    "StateTransitionHookError",
    "get_next_sequence",
]
