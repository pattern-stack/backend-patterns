"""Semantic phases for state machine visualization.

Phases provide business-semantic grouping for states, enabling:
- Consistent color coding across all EventPattern implementations
- Kanban-style board columns
- Progress indicators
- Unified reporting across entity types
"""

from enum import Enum
from typing import Literal

StatusColor = Literal["neutral", "info", "warning", "success", "error"]


class StatePhase(str, Enum):
    """Canonical semantic phases for state machines.

    These map to UI status colors universally across Pattern Stack.
    Implementations assign their states to these phases.
    """

    INITIAL = "initial"
    ACTIVE = "active"
    PENDING = "pending"
    SUCCESS = "success"
    FAILURE = "failure"
    ARCHIVED = "archived"


PHASE_STATUS_COLORS: dict[StatePhase, StatusColor] = {
    StatePhase.INITIAL: "neutral",
    StatePhase.ACTIVE: "info",
    StatePhase.PENDING: "warning",
    StatePhase.SUCCESS: "success",
    StatePhase.FAILURE: "error",
    StatePhase.ARCHIVED: "neutral",
}

PHASE_LABELS: dict[StatePhase, str] = {
    StatePhase.INITIAL: "Not Started",
    StatePhase.ACTIVE: "In Progress",
    StatePhase.PENDING: "Pending",
    StatePhase.SUCCESS: "Completed",
    StatePhase.FAILURE: "Failed",
    StatePhase.ARCHIVED: "Archived",
}

# Default phase for states not explicitly mapped
DEFAULT_PHASE = StatePhase.ACTIVE
