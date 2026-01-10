"""Pattern base classes for Pattern Stack framework.

This module provides base pattern classes that enable rapid development
through configuration-driven code generation and progressive enhancement.
Now includes automatic change tracking for all patterns.
"""

from pattern_stack.atoms.patterns.actor import ActorPattern
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.broadcast import BroadcastConfig
from pattern_stack.atoms.patterns.catalog import CatalogPattern
from pattern_stack.atoms.patterns.categorical import CategoricalPattern
from pattern_stack.atoms.patterns.context import (
    ContextManager,
    get_current_user_id,
    set_current_user_id,
)
from pattern_stack.atoms.patterns.decorators import (
    ActivityTrackingError,
    activity_trigger,
    add_activity_monitoring_hook,
    get_activity_metrics,
    tracks_activity,
)
from pattern_stack.atoms.patterns.event import (
    EventPattern,
    InvalidStateTransitionError,
    StateTransitionHookError,
)
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin
from pattern_stack.atoms.patterns.phases import (
    DEFAULT_PHASE,
    PHASE_LABELS,
    PHASE_STATUS_COLORS,
    StatePhase,
)
from pattern_stack.atoms.patterns.relational import RelationalPattern
from pattern_stack.atoms.patterns.schemas.ui import UISchemaBase
from pattern_stack.atoms.patterns.scope import (
    ScopeRegistry,
    cleanup_session,
    get_all_scopes,
    get_scope,
    initialize_session,
)
from pattern_stack.atoms.patterns.ui_config import FieldUIConfig

# Re-export event types for convenience when using EventPattern
# These are commonly needed together with EventPattern
from pattern_stack.atoms.shared.events import EventCategory, EventData

__all__ = [
    "DEFAULT_PHASE",
    "PHASE_LABELS",
    "PHASE_STATUS_COLORS",
    "ActivityTrackingError",
    "ActorPattern",
    "BasePattern",
    "BroadcastConfig",
    "CatalogPattern",
    "CategoricalPattern",
    "ContextManager",
    "EventCategory",
    "EventData",
    "EventPattern",
    "Field",
    "FieldUIConfig",
    "InvalidStateTransitionError",
    "ReferenceNumberMixin",
    "RelationalPattern",
    "ScopeRegistry",
    "StatePhase",
    "StateTransitionHookError",
    "UISchemaBase",
    "activity_trigger",
    "add_activity_monitoring_hook",
    "cleanup_session",
    "get_activity_metrics",
    "get_all_scopes",
    "get_current_user_id",
    "get_scope",
    "initialize_session",
    "set_current_user_id",
    "tracks_activity",
]
