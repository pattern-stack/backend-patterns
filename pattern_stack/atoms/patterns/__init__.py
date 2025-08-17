"""Pattern base classes for Pattern Stack framework.

This module provides base pattern classes that enable rapid development
through configuration-driven code generation and progressive enhancement.
"""

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.db_pattern import DBPattern
from pattern_stack.atoms.patterns.event import (
    DBEventPattern,
    EventPattern,
    InvalidStateTransitionError,
    StateTransitionHookError,
)
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.patterns.sequences import Sequence, get_next_sequence
from pattern_stack.atoms.patterns.utils import (
    generate_column_from_pydantic_field,
    pydantic_to_sqlalchemy_model,
)

__all__ = [
    "BasePattern",
    "DBEventPattern",
    "DBPattern",
    "EventPattern",
    "Field",
    "InvalidStateTransitionError",
    "Sequence",
    "StateTransitionHookError",
    "generate_column_from_pydantic_field",
    "get_next_sequence",
    "pydantic_to_sqlalchemy_model",
]
