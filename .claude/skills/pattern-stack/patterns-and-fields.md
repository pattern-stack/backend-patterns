# Patterns & Fields Reference

## Pattern Hierarchy
```
UUIDMixin → BasePattern → EventPattern
                        → ActorPattern
                        → CatalogPattern
                        → CategoricalPattern
                        → RelationalPattern
```
All patterns include `ReferenceNumberMixin` (except BasePattern which can opt in).
Patterns are composable: `class Customer(ActorPattern, EventPattern)` works.

---

## BasePattern

**File**: `pattern_stack/atoms/patterns/base.py`

Built-in fields: `id` (UUID), `created_at`, `updated_at` (both UTC timestamps).

### Pattern Inner Class Configuration
```python
class MyModel(BasePattern):
    __tablename__ = "my_models"

    class Pattern:
        entity = "my_model"              # Event emission identifier
        features = ["audit", "validation"]
        track_changes = True             # Enable change tracking
        change_retention = "365d"        # How long to keep change history
        track_changes_exclude = ["updated_at"]  # Fields to skip
        emit_lifecycle_events = True     # Emit create/update/delete events
        field_defaults = {               # Default values applied at __init__
            "status": "draft",
            "is_active": True,
        }
        field_ui = {                     # Schema-level UI config
            "name": {"ui_type": "text", "ui_importance": "primary"},
        }
        broadcast = BroadcastConfig(     # Real-time broadcast config
            channel="my_model",
            events=["created", "updated"],
        )
```

### Key Methods
- `_get_change_history(field_name, limit=100)` — audit trail for a field
- `_emit_event_sync(event_data)` — emit to event store

---

## EventPattern

**File**: `pattern_stack/atoms/patterns/event.py`

Adds: `state` (str, indexed), `deleted_at` (soft delete).

### State Machine Configuration
```python
class Order(EventPattern):
    __tablename__ = "orders"

    class Pattern:
        entity = "order"
        initial_state = "pending"
        states = {
            "pending": ["confirmed", "cancelled"],
            "confirmed": ["shipped", "cancelled"],
            "shipped": ["delivered", "returned"],
            "delivered": ["returned"],
            "cancelled": [],
            "returned": [],
        }
        state_phases = {
            "pending": StatePhase.PENDING,      # yellow
            "confirmed": StatePhase.ACTIVE,     # blue
            "shipped": StatePhase.ACTIVE,       # blue
            "delivered": StatePhase.SUCCESS,    # green
            "cancelled": StatePhase.FAILURE,    # red
            "returned": StatePhase.FAILURE,     # red
        }
        emit_state_transitions = True
```

### Key Methods
- `transition_to(new_state)` — validate and transition, emits event
- `can_transition_to(state)` → bool
- `get_allowed_transitions()` → list[str]
- `soft_delete()` — sets `deleted_at`
- `restore()` — clears `deleted_at`

### Transition Hooks
```python
class Pattern:
    before_transition_hooks = {
        ("pending", "confirmed"): [validate_payment],
    }
    after_transition_hooks = {
        ("confirmed", "shipped"): [notify_customer],
    }
```

### StatePhase Enum
`INITIAL` (neutral), `ACTIVE` (blue), `PENDING` (yellow), `SUCCESS` (green), `FAILURE` (red), `ARCHIVED` (neutral)

---

## ActorPattern

**File**: `pattern_stack/atoms/patterns/actor.py`

Adds: `display_name` (required), `actor_type` (required: user/organization/system/service/account), `email`, `phone`, `profile_data` (dict), `external_id`, `integration_metadata` (dict), `last_activity_at`, `activity_count`.

### Key Methods
- `record_activity()` — update timestamp + increment count
- `is_contactable()` — True for user/organization types
- `set_contact_info(email=None, phone=None)` — validates and sets
- `get_activity_metrics()` → dict

### Activity Tracking Decorators
```python
from pattern_stack.atoms.patterns import tracks_activity, activity_trigger

@tracks_activity
async def process(self): ...  # Auto-calls record_activity()

@activity_trigger("member_added")
def add_member(self, user): ...
```

---

## CatalogPattern

**File**: `pattern_stack/atoms/patterns/catalog.py`

Adds: `name`, `sku` (unique), `description`, `stock_quantity`, `reserved_quantity`, `minimum_stock`, `base_price`, `sale_price`, `cost_price`, `category_id` (UUID FK), `tags` (list), `weight`, `dimensions` (dict), `version` (optimistic locking).

### Key Methods
- `available_quantity` → int (stock - reserved)
- `is_low_stock()` → bool
- `adjust_stock(quantity_delta)` — change stock
- `reserve_stock(quantity)` → bool
- `get_stock_metrics()` → dict
- Class: `bulk_update_stock(db, updates)`, `find_low_stock_items(db)`, `find_by_category(db, category_id)`

---

## CategoricalPattern

**File**: `pattern_stack/atoms/patterns/categorical.py`

Adds: `name` (required), `slug` (unique, auto-generated), `description`, `color` (hex), `icon`, `is_active` (default True), `sort_order`.

Slug auto-generated from name: unicode normalized → lowercase → hyphenated.

---

## RelationalPattern

**File**: `pattern_stack/atoms/patterns/relational.py`

Adds: `entity_a_type`, `entity_a_id`, `entity_b_type`, `entity_b_id`, `relationship_type`, `relationship_metadata` (dict, max 10KB), `is_active`, `started_at`, `ended_at`.

Constraints: no self-relationships, ended_at > started_at.

Class methods: `get_relations_for_entity(db, entity_id, entity_type)`, `get_active_relations(db, entity_id, entity_type)`.

---

## Field System

**File**: `pattern_stack/atoms/patterns/fields.py`

### Complete Parameter Reference

| Parameter | Type | Default | Purpose |
|-----------|------|---------|---------|
| `field_type` | type | required | Python type (str, int, bool, float, Decimal, UUID, datetime, date, dict, list, bytes) |
| `required` | bool | False | Sets nullable=False |
| `nullable` | bool | None | Explicit override (takes precedence over required) |
| `unique` | bool | False | UNIQUE constraint |
| `index` | bool | False | Create database index |
| `default` | Any | None | Python-side default (value or callable) |
| `server_default` | str | None | SQL default expression |
| `onupdate` | Any | None | Trigger on UPDATE |
| `foreign_key` | str | None | FK reference: `"table.column"` |
| `min` | number | None | Numeric minimum (CHECK constraint) |
| `max` | number | None | Numeric maximum |
| `min_length` | int | None | String minimum length |
| `max_length` | int | None | String maximum length |
| `choices` | list | None | Valid values (IN constraint) |
| `description` | str | None | Field comment |
| `ui_type` | str | None | Display type (text, money, date, email, url, phone, boolean, badge, status, entity, user, json, image, rating, color, file) |
| `ui_importance` | str | "tertiary" | primary, secondary, tertiary |
| `ui_label` | str | None | Business-friendly name |
| `ui_group` | str | None | UI grouping |
| `ui_visible` | bool | True | Show in UI |
| `measure` | bool | False | Semantic: aggregatable metric |
| `agg` | str | "sum" | Aggregation type (sum, count, avg, min, max) |
| `dimension` | bool | False | Semantic: grouping/filtering attribute |

### Type Mapping
| Python | SQLAlchemy | Notes |
|--------|-----------|-------|
| `str` | `String(max_length)` or `Text` | Text if no max_length |
| `int` | `Integer` | |
| `bool` | `Boolean` | |
| `float` | `Numeric` | |
| `Decimal` | `Numeric(10,2)` | |
| `UUID` | `PostgresUUID` | |
| `datetime` | `DateTime(timezone=True)` | |
| `date` | `Date` | |
| `dict` | `MutableDict(JSON)` | |
| `list` | `MutableList(JSON)` | |
| `bytes` | `LargeBinary` | |

### Examples
```python
# Simple
name = Field(str, required=True, max_length=100)
price = Field(Decimal, required=True, min=0.01)
stock = Field(int, default=0, min=0)
status = Field(str, default="draft", choices=["draft", "published"])

# Foreign key
category_id = Field(UUID, foreign_key="categories.id", required=True, index=True)

# UI-enriched
amount = Field(Decimal, required=True, ui_type="money", ui_importance="primary",
               ui_label="Transaction Amount")

# Semantic layer
revenue = Field(Decimal, measure=True, agg="sum")
region = Field(str, dimension=True)
```

---

## Services

**File**: `pattern_stack/atoms/patterns/services/base.py`

### BaseService[ModelT, CreateSchemaT, UpdateSchemaT]

Inherited methods (do NOT reimplement):
- `create(db, data)` → ModelT
- `get(db, id)` → ModelT | None
- `update(db, id, data)` → ModelT
- `delete(db, id, soft=True)` → bool
- `list(db, offset=0, limit=100, filters=None, order_by=None)` → tuple[list, int]
- `exists(db, **filters)` → bool
- `count(db, **filters)` → int
- `bulk_create(db, items)`, `bulk_update(db, updates)`, `bulk_delete(db, ids)`
- `get_by_field(db, field_name, field_value)` → ModelT | None

With WAL LSN (for sync): `create_with_lsn`, `update_with_lsn`, `delete_with_lsn`

### EventService (for EventPattern models)
Adds: `transition_state(db, id, target_state, metadata=None, reason=None)` → ModelT | None

---

## Context & Scopes

```python
from pattern_stack.atoms.patterns import (
    ContextManager, get_current_user_id, set_current_user_id,
    ScopeRegistry, initialize_session, get_scope,
)

# Set user context
with ContextManager(user_id=some_uuid):
    # All operations within know the current user
    pass

# Register scopes (multi-tenant)
@ScopeRegistry.register("household_ids")
async def load_households(db, user_id):
    return await get_user_households(db, user_id)

# Use in request
await initialize_session(db, user_id)
household_ids = get_scope("household_ids")
```
