"""Shared atomic components for cross-cutting concerns.

This module exports commonly used shared components that can be
used throughout the application.

Note: config_loader components are not imported by default to avoid
performance overhead. Import them explicitly when needed:
    from pattern_stack.atoms.shared.config_loader import get_config_loader
"""

from pattern_stack.atoms.config.settings import Settings, get_settings, settings
from pattern_stack.atoms.shared.events import (
    Event,
    EventBus,
    EventTypes,
    get_event_bus,
    reset_events,
    setup_events,
)

__all__ = [
    "Event",
    "EventBus",
    "EventTypes",
    "Settings",
    "get_event_bus",
    "get_settings",
    "reset_events",
    "settings",
    "setup_events",
]
