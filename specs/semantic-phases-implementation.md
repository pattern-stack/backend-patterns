# Semantic Phases for EventPattern

## Overview

Add semantic phase grouping to EventPattern state machines, enabling consistent UI color coding across all Pattern Stack implementations.

**Problem:** Each frontend currently hardcodes state → color mappings (e.g., `getStageStatusColor()`). New states require frontend code changes.

**Solution:** Pattern Stack defines 6 canonical phases with colors. Implementations map their states to phases. Frontend reads phase → color from metadata.

## Design Principles

1. **States are what you manage. Phases are what you observe.**
2. Phases are derived from states, never set directly
3. One event per transition (phase info enriches existing state event)
4. Backwards compatible - existing EventPattern implementations work unchanged

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         STATE MACHINE                            │
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │   INITIAL    │    │    ACTIVE    │    │   PENDING    │       │
│  │  (neutral)   │    │    (info)    │    │  (warning)   │       │
│  │              │    │              │    │              │       │
│  │ • prospect   │───▶│ • qualifying │───▶│ • closing    │       │
│  │ • draft      │    │ • presenting │    │ • review     │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│                                                 │                │
│                              ┌──────────────────┼──────────────┐ │
│                              ▼                  ▼              │ │
│                      ┌──────────────┐    ┌──────────────┐      │ │
│                      │   SUCCESS    │    │   FAILURE    │      │ │
│                      │  (success)   │    │   (error)    │      │ │
│                      │              │    │              │      │ │
│                      │ • closed_won │    │ • closed_lost│      │ │
│                      │ • completed  │    │ • rejected   │      │ │
│                      └──────────────┘    └──────────────┘      │ │
└─────────────────────────────────────────────────────────────────┘
```

## Canonical Phases

Pattern Stack defines exactly 6 semantic phases:

| Phase | Color | Use Case |
|-------|-------|----------|
| `initial` | `neutral` | New, draft, not yet started |
| `active` | `info` | In progress, being worked |
| `pending` | `warning` | Waiting, blocked, needs decision |
| `success` | `success` | Completed successfully, won |
| `failure` | `error` | Failed, lost, rejected |
| `archived` | `neutral` | Inactive, closed, historical |

## Implementation Steps

### Step 1: Create phases.py

**File:** `pattern_stack/atoms/patterns/phases.py`

```python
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
```

### Step 2: Update __init__.py exports

**File:** `pattern_stack/atoms/patterns/__init__.py`

Add exports:
```python
from pattern_stack.atoms.patterns.phases import (
    StatePhase,
    PHASE_STATUS_COLORS,
    PHASE_LABELS,
    DEFAULT_PHASE,
)
```

### Step 3: Add phase resolution to EventPattern

**File:** `pattern_stack/atoms/patterns/event.py`

Add imports at top:
```python
from pattern_stack.atoms.patterns.phases import (
    StatePhase,
    PHASE_STATUS_COLORS,
    DEFAULT_PHASE,
)
```

Add classmethod to EventPattern class:
```python
@classmethod
def get_state_phase(cls, state: str) -> StatePhase:
    """Get the semantic phase for a state.

    Looks up phase in Pattern.state_phases config.
    Falls back to DEFAULT_PHASE if not mapped.

    Args:
        state: The state to get the phase for

    Returns:
        StatePhase enum value
    """
    pattern_config = getattr(cls, "Pattern", None)
    if pattern_config:
        state_phases = getattr(pattern_config, "state_phases", {})
        if state in state_phases:
            phase_value = state_phases[state]
            if isinstance(phase_value, StatePhase):
                return phase_value
            # Handle string values
            try:
                return StatePhase(phase_value)
            except ValueError:
                pass
    return DEFAULT_PHASE
```

### Step 4: Enrich state change event metadata

**File:** `pattern_stack/atoms/patterns/event.py`

Modify `_emit_state_event_sync` method, update the metadata dict:

```python
def _emit_state_event_sync(self, old_state: str, new_state: str) -> None:
    """Emit a state transition event from sync context."""
    pattern_config = getattr(self.__class__, "Pattern", None)
    entity = (
        getattr(pattern_config, "entity", self.__class__.__name__.lower())
        if pattern_config
        else self.__class__.__name__.lower()
    )

    # Get phases for old and new states
    phase_from = self.get_state_phase(old_state)
    phase_to = self.get_state_phase(new_state)

    # Build event data
    event_data = EventData(
        event_category=EventCategory.STATE,
        event_type=f"{entity}.state_changed",
        entity_type=self.__class__.__name__,
        entity_id=self.id,
        state_from=old_state,
        state_to=new_state,
        metadata={
            "allowed_next": self.get_allowed_transitions(),
            "reference_number": self.reference_number,
            "phase_from": phase_from.value,
            "phase_to": phase_to.value,
        },
        user_id=get_current_user_id(),
        timestamp=datetime.now(UTC),
        expires_at=self._calculate_event_expiry(),
    )

    # ... rest of method unchanged
```

### Step 5: Add UI metadata to state Field

**File:** `pattern_stack/atoms/patterns/event.py`

Update the state Field definition:

```python
state = Field(
    str,
    max_length=50,
    required=True,
    index=True,
    description="Current state in the state machine",
    ui_label="Status",
    ui_type="status",
    ui_importance="primary",
    ui_sortable=True,
    ui_filterable=True,
)
```

### Step 6: Add metadata enrichment hook to introspection

**File:** `pattern_stack/atoms/metadata/introspection.py`

Add near the end of `introspect_model` function, before returning:

```python
def introspect_model(
    model_class: type,
    config_overrides: dict | None = None,
    view: str = "list",
    exclude_columns: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Introspect model for field metadata."""
    # ... existing implementation ...

    # Allow model class to enrich its own field metadata
    if hasattr(model_class, "_enrich_field_metadata"):
        fields = model_class._enrich_field_metadata(fields)

    return fields
```

### Step 7: Implement _enrich_field_metadata in EventPattern

**File:** `pattern_stack/atoms/patterns/event.py`

Add classmethod to EventPattern:

```python
@classmethod
def _enrich_field_metadata(cls, fields: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Enrich field metadata with phase information.

    Injects statusColors mapping into the state field's format,
    derived from the state_phases configuration.

    Args:
        fields: List of field metadata dicts from introspection

    Returns:
        Enriched field metadata list
    """
    pattern_config = getattr(cls, "Pattern", None)
    if not pattern_config:
        return fields

    states = getattr(pattern_config, "states", {})
    state_phases = getattr(pattern_config, "state_phases", {})

    if not states:
        return fields

    # Build state → color mapping
    status_colors: dict[str, str] = {}
    for state_name in states.keys():
        phase = state_phases.get(state_name, DEFAULT_PHASE)
        if isinstance(phase, str):
            try:
                phase = StatePhase(phase)
            except ValueError:
                phase = DEFAULT_PHASE
        status_colors[state_name] = PHASE_STATUS_COLORS[phase]

    # Inject into state field
    for field in fields:
        if field.get("field") == "state":
            if "format" not in field:
                field["format"] = {}
            field["format"]["statusColors"] = status_colors
            break

    return fields
```

### Step 8: Add tests

**File:** `tests/atoms/patterns/test_phases.py`

```python
"""Tests for semantic phases."""

import pytest
from pattern_stack.atoms.patterns.phases import (
    StatePhase,
    PHASE_STATUS_COLORS,
    PHASE_LABELS,
    DEFAULT_PHASE,
)
from pattern_stack.atoms.patterns import EventPattern, Field


class TestStatePhase:
    """Tests for StatePhase enum."""

    def test_all_phases_have_colors(self):
        """Every phase must have a color mapping."""
        for phase in StatePhase:
            assert phase in PHASE_STATUS_COLORS

    def test_all_phases_have_labels(self):
        """Every phase must have a label."""
        for phase in StatePhase:
            assert phase in PHASE_LABELS

    def test_default_phase_is_valid(self):
        """Default phase must be a valid StatePhase."""
        assert DEFAULT_PHASE in StatePhase


class TestEventPatternPhases:
    """Tests for EventPattern phase integration."""

    def test_get_state_phase_with_mapping(self):
        """States with explicit phase mapping return correct phase."""
        class Order(EventPattern):
            class Pattern:
                entity = "order"
                states = {"draft": ["submitted"], "submitted": []}
                state_phases = {
                    "draft": StatePhase.INITIAL,
                    "submitted": StatePhase.ACTIVE,
                }

        assert Order.get_state_phase("draft") == StatePhase.INITIAL
        assert Order.get_state_phase("submitted") == StatePhase.ACTIVE

    def test_get_state_phase_unmapped_returns_default(self):
        """States without mapping return DEFAULT_PHASE."""
        class Order(EventPattern):
            class Pattern:
                entity = "order"
                states = {"draft": ["submitted"], "submitted": []}
                # No state_phases defined

        assert Order.get_state_phase("draft") == DEFAULT_PHASE
        assert Order.get_state_phase("unknown") == DEFAULT_PHASE

    def test_get_state_phase_string_values(self):
        """String phase values are converted to StatePhase."""
        class Order(EventPattern):
            class Pattern:
                entity = "order"
                states = {"draft": []}
                state_phases = {"draft": "initial"}  # String, not enum

        assert Order.get_state_phase("draft") == StatePhase.INITIAL

    def test_enrich_field_metadata_adds_status_colors(self):
        """_enrich_field_metadata injects statusColors into state field."""
        class Order(EventPattern):
            class Pattern:
                entity = "order"
                states = {
                    "draft": ["submitted"],
                    "submitted": ["completed"],
                    "completed": [],
                }
                state_phases = {
                    "draft": StatePhase.INITIAL,
                    "submitted": StatePhase.ACTIVE,
                    "completed": StatePhase.SUCCESS,
                }

        fields = [
            {"field": "id", "type": "uuid"},
            {"field": "state", "type": "status"},
        ]

        enriched = Order._enrich_field_metadata(fields)

        state_field = next(f for f in enriched if f["field"] == "state")
        assert "format" in state_field
        assert "statusColors" in state_field["format"]
        assert state_field["format"]["statusColors"] == {
            "draft": "neutral",
            "submitted": "info",
            "completed": "success",
        }
```

**File:** `tests/atoms/metadata/test_introspection_phases.py`

```python
"""Tests for phase metadata enrichment in introspection."""

import pytest
from pattern_stack.atoms.metadata.introspection import introspect_model
from pattern_stack.atoms.patterns import EventPattern, Field
from pattern_stack.atoms.patterns.phases import StatePhase


class TestIntrospectionPhaseEnrichment:
    """Tests for _enrich_field_metadata hook in introspection."""

    def test_introspect_model_calls_enrich_hook(self):
        """introspect_model should call _enrich_field_metadata if present."""
        class Order(EventPattern):
            class Pattern:
                entity = "order"
                states = {"draft": ["done"], "done": []}
                state_phases = {
                    "draft": StatePhase.INITIAL,
                    "done": StatePhase.SUCCESS,
                }

            name = Field(str, required=True, ui_label="Name")

        fields = introspect_model(Order)

        state_field = next((f for f in fields if f["field"] == "state"), None)
        assert state_field is not None
        assert "format" in state_field
        assert "statusColors" in state_field["format"]
        assert state_field["format"]["statusColors"]["draft"] == "neutral"
        assert state_field["format"]["statusColors"]["done"] == "success"
```

## Usage Example

After implementation, models use semantic phases like this:

```python
from pattern_stack.atoms.patterns import EventPattern, Field
from pattern_stack.atoms.patterns.phases import StatePhase


class Account(EventPattern):
    """Account with semantic phase mapping."""

    class Pattern:
        entity = "account"
        reference_prefix = "ACC"
        initial_state = "prospect"

        states = {
            "prospect": ["qualifying", "archived"],
            "qualifying": ["presenting", "prospect", "archived"],
            "presenting": ["closing", "qualifying", "archived"],
            "closing": ["closed_won", "closed_lost"],
            "closed_won": [],
            "closed_lost": ["prospect"],
            "archived": [],
        }

        state_phases = {
            "prospect": StatePhase.INITIAL,
            "qualifying": StatePhase.ACTIVE,
            "presenting": StatePhase.ACTIVE,
            "closing": StatePhase.PENDING,
            "closed_won": StatePhase.SUCCESS,
            "closed_lost": StatePhase.FAILURE,
            "archived": StatePhase.ARCHIVED,
        }

    name = Field(str, required=True, ui_label="Account Name")
    # ... other fields
```

## API Response

The `/fields/metadata` endpoint will return:

```json
{
  "columns": [
    {
      "field": "state",
      "label": "Status",
      "type": "status",
      "importance": "primary",
      "sortable": true,
      "filterable": true,
      "format": {
        "statusColors": {
          "prospect": "neutral",
          "qualifying": "info",
          "presenting": "info",
          "closing": "warning",
          "closed_won": "success",
          "closed_lost": "error",
          "archived": "neutral"
        }
      }
    }
  ]
}
```

## State Change Event

Events now include phase information:

```json
{
  "event_type": "account.state_changed",
  "state_from": "qualifying",
  "state_to": "closing",
  "metadata": {
    "allowed_next": ["closed_won", "closed_lost"],
    "reference_number": "ACC-2025-0042",
    "phase_from": "active",
    "phase_to": "pending"
  }
}
```

## Backwards Compatibility

- Existing EventPattern subclasses without `state_phases` continue to work
- Unmapped states default to `ACTIVE` phase (info color)
- No breaking changes to state machine behavior
- Phase info is additive metadata only

## Files Changed

| File | Change Type |
|------|-------------|
| `pattern_stack/atoms/patterns/phases.py` | New file |
| `pattern_stack/atoms/patterns/__init__.py` | Add exports |
| `pattern_stack/atoms/patterns/event.py` | Add methods, update Field |
| `pattern_stack/atoms/metadata/introspection.py` | Add enrichment hook |
| `tests/atoms/patterns/test_phases.py` | New tests |
| `tests/atoms/metadata/test_introspection_phases.py` | New tests |

## Estimated Effort

~2 hours total implementation + testing
