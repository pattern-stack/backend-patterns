X# Event Category Semantics: LIFECYCLE vs ACTIVITY vs BUSINESS

## Overview

This spec clarifies when to use each `EventCategory` in Pattern Stack, particularly the distinction between `LIFECYCLE`, `ACTIVITY`, and `BUSINESS` events.

---

## Event Categories

### LIFECYCLE — Entity Existence Events

**Purpose**: Track when entities are created, modified, or deleted. These are CRUD-level events about the entity's existence.

**When to use**:
- Entity creation (`*.created`)
- Entity deletion/archival (`*.deleted`, `*.archived`, `*.deprecated`)
- Entity restoration (`*.restored`)
- Long-running process boundaries (`*.started`, `*.ended`, `*.completed`, `*.failed`)

**Examples**:
```
conversation.created      # New conversation entity created
conversation.started      # Execution began
conversation.ended        # Execution completed
conversation.failed       # Execution failed
role.deprecated           # Role marked as deprecated
context_package.archived  # ContextPackage archived
```

**Characteristics**:
- Always persisted
- Usually broadcast
- Represents lifecycle milestones, not intermediate activity

---

### ACTIVITY — Action Events (During Execution)

**Purpose**: Track significant actions performed BY or ON behalf of an entity during its active lifecycle. These are "doing" events, not "being" events.

**When to use**:
- Tool/function invocations (`*.tool_call_started`, `*.tool_call_ended`)
- Decision points (`*.decision_made`, `*.judgment_applied`)
- External API calls (`*.api_requested`, `*.api_responded`)
- User interactions mid-process (`*.user_prompted`, `*.user_responded`)

**Examples**:
```
conversation.tool_call_started   # Agent invoked a tool
conversation.tool_call_ended     # Tool returned result
conversation.message_sent        # Message added during execution
agent.thought_logged             # Agent reasoning step recorded
```

**Characteristics**:
- Always persisted (creates audit trail)
- Usually broadcast (real-time visibility)
- High-frequency during active execution

---

### BUSINESS — Domain-Specific Events

**Purpose**: Track domain-specific business events that have semantic meaning beyond CRUD or execution activity.

**When to use**:
- Domain state changes (`payment.authorized`, `rental.checked_out`)
- Business rule triggers (`invoice.overdue`, `subscription.renewed`)
- Integration events (`webhook.received`, `sync.completed`)

**Examples**:
```
rental.payment_authorized     # Business: payment succeeded
rental.damage_reported        # Business: damage claim filed
order.shipped                 # Business: order left warehouse
subscription.cancelled        # Business: customer churned
```

**Characteristics**:
- Always persisted
- Broadcast based on importance
- Domain-specific semantics (requires domain knowledge to interpret)

---

### UI — Ephemeral Events (Never Persisted)

**Purpose**: Real-time UI updates that don't need persistence.

**When to use**:
- Streaming content chunks (`*.chunk`, `*.progress`)
- Typing indicators (`*.typing`)
- Presence updates (`*.online`, `*.viewing`)

**Examples**:
```
conversation.message_chunk    # Token streaming chunk
upload.progress               # File upload percentage
user.typing                   # User is typing indicator
```

**Characteristics**:
- Never persisted
- Always broadcast
- High-frequency, ephemeral

---

## Decision Tree

```
Is this about entity creation/deletion/start/end?
  → YES: LIFECYCLE

Is this an action performed during execution?
  → YES: ACTIVITY

Is this a domain-specific business event?
  → YES: BUSINESS

Is this ephemeral UI feedback?
  → YES: UI

Does it track field-level changes?
  → YES: CHANGE

Is it a state machine transition?
  → YES: STATE
```

---

## Agentic Framework Mapping

| Event | Category | Rationale |
|-------|----------|-----------|
| `conversation.created` | LIFECYCLE | Entity existence |
| `conversation.started` | LIFECYCLE | Execution boundary |
| `conversation.ended` | LIFECYCLE | Execution boundary |
| `conversation.failed` | LIFECYCLE | Execution boundary |
| `conversation.tool_call_started` | ACTIVITY | Action during execution |
| `conversation.tool_call_ended` | ACTIVITY | Action during execution |
| `conversation.message_completed` | ACTIVITY | Action during execution |
| `conversation.message_chunk` | UI | Ephemeral streaming |
| `role.deprecated` | LIFECYCLE | Entity existence change |

---

## Implementation Notes

### Pattern Configuration

Patterns should specify their default event behavior per category:

```python
class Conversation(AgenticPattern):
    class Pattern:
        event_behavior = {
            EventCategory.LIFECYCLE: {"persist": True, "broadcast": True},
            EventCategory.ACTIVITY: {"persist": True, "broadcast": True},
            EventCategory.UI: {"persist": False, "broadcast": True},
        }
```

### Querying by Category

```python
# Get all lifecycle events for an entity
lifecycle_events = await event_store.query(EventFilters(
    entity_id=conversation.id,
    event_category=EventCategory.LIFECYCLE,
))

# Get execution activity only
activity_events = await event_store.query(EventFilters(
    entity_id=conversation.id,
    event_category=EventCategory.ACTIVITY,
))
```

---

## Revision History

| Date | Version | Author | Description |
|------|---------|--------|-------------|
| 2025-12-07 | 1.0.0 | Antigravity | Initial spec for agentic-patterns integration |
