"""Capabilities for Pattern Stack models.

Capabilities provide composable functionality that can be added to models
via the __capabilities__ class attribute. Each capability can:

1. Configure model behavior by setting Pattern class attributes
2. Expose API endpoints via get_router()
3. Integrate with other Pattern Stack subsystems

Example:
    >>> from pattern_stack.atoms.capabilities import HistoryCapability
    >>> from pattern_stack.atoms.patterns import EventPattern
    >>>
    >>> class Order(EventPattern):
    ...     __tablename__ = "orders"
    ...     __capabilities__ = [
    ...         HistoryCapability(
    ...             track_changes=True,
    ...             track_state=True,
    ...             expose_api=True,
    ...         )
    ...     ]
"""

from pattern_stack.atoms.capabilities.history import HistoryCapability
from pattern_stack.atoms.capabilities.protocol import Capability

__all__ = [
    "Capability",
    "HistoryCapability",
]
