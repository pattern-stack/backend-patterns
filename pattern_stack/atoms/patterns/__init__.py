"""Pattern base classes for Pattern Stack framework.

This module provides base pattern classes that enable rapid development
through configuration-driven code generation and progressive enhancement.
Now includes automatic change tracking for all patterns.
"""

from pattern_stack.atoms.patterns.actor import ActorPattern
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.catalog import CatalogPattern
from pattern_stack.atoms.patterns.categorical import CategoricalPattern
from pattern_stack.atoms.patterns.context import (
    ContextManager,
    get_current_user_id,
    set_current_user_id,
)
from pattern_stack.atoms.patterns.event import (
    EventPattern,
    InvalidStateTransitionError,
    StateTransitionHookError,
)
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin
from pattern_stack.atoms.patterns.relational import RelationalPattern
from pattern_stack.atoms.patterns.sequences import Sequence, get_next_sequence

__all__ = [
    "ActorPattern",
    "BasePattern",
    "CatalogPattern",
    "CategoricalPattern",
    "ContextManager",
    "EventPattern",
    "Field",
    "InvalidStateTransitionError",
    "ReferenceNumberMixin",
    "RelationalPattern",
    "Sequence",
    "StateTransitionHookError",
    "get_current_user_id",
    "get_next_sequence",
    "set_current_user_id",
]
