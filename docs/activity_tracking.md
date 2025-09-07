# Automatic Activity Tracking for ActorPattern

## Overview

Pattern Stack now provides automatic activity tracking for `ActorPattern` entities, eliminating the need to manually call `record_activity()` throughout your code. This feature provides three complementary approaches that can be used independently or together.

## Background

Activity tracking (`last_activity_at`, `activity_count`) is distinct from change tracking (audit trail of field modifications):

- **Change Tracking**: Automatic technical audit trail of all field modifications
- **Activity Tracking**: Business-level metrics about meaningful entity interactions

## Three Approaches to Automatic Activity Tracking

### 1. Decorator Pattern (`@tracks_activity`)

The simplest approach for tracking activity on specific methods:

```python
from pattern_stack.atoms.patterns import ActorPattern, tracks_activity

class User(ActorPattern):
    @tracks_activity
    async def update_profile(self, data):
        """Activity automatically tracked after execution."""
        self.profile_data.update(data)

    @tracks_activity(activity_type="password_changed")
    async def change_password(self, new_password):
        """Custom activity type for specific tracking."""
        self.password_hash = hash_password(new_password)
```

**Options:**
- `actor_param`: Specify which parameter contains the actor (default: `self`)
- `actor_attr`: Access nested actors (e.g., `"entity.actor"`)
- `activity_type`: Custom activity type for event metadata
- `include_metadata`: Include method arguments in activity events (default: `True`)

**Service Layer Usage:**
```python
class HouseholdService:
    @tracks_activity(actor_param="household")
    async def add_member(self, household: Household, user: User):
        """Track activity on the household parameter."""
        household.members.append(user)
```

### 2. Pattern Configuration

Define activity triggers at the pattern level for automatic tracking:

```python
class Household(ActorPattern):
    class Pattern:
        entity = "household"
        reference_prefix = "HH"

        # Methods matching these names will automatically track activity
        activity_triggers = [
            "member_added",
            "member_removed",
            "budget_updated",
            "created",      # SQLAlchemy after_insert
            "updated",      # SQLAlchemy after_update
        ]

    def member_added(self, user):
        """Activity automatically tracked due to Pattern.activity_triggers."""
        self.members.append(user)
```

**Supported SQLAlchemy Events:**
- `created` or `entity_created`: Tracks on entity creation
- `updated` or `entity_updated`: Tracks on entity updates
- `deleted` or `entity_deleted`: Tracks on entity deletion

### 3. Event-Driven Tracking

Use the `@activity_trigger` decorator for explicit event-based tracking:

```python
from pattern_stack.atoms.patterns import activity_trigger

class Organization(ActorPattern):
    class Pattern:
        activity_triggers = ["member_added", "settings_changed"]

    @activity_trigger("member_added")
    def add_member(self, member):
        """Tracks activity if 'member_added' is in activity_triggers."""
        self.members.append(member)
```

## Activity Events

When activity is tracked, the framework automatically emits `ACTIVITY` category events that can be queried:

```python
from pattern_stack.atoms.events import EventCategory, EventFilters, get_event_store

# Query activity events
event_store = get_event_store()
events = await event_store.query(EventFilters(
    event_category=EventCategory.ACTIVITY,
    entity_type="Household",
    entity_id=household_id
))
```

Event metadata includes:
- `method`: The method that triggered activity
- `activity_type`: Type of activity performed
- `actor_type`: Type of actor (user, organization, etc.)
- `display_name`: Actor's display name

## Migration Guide

### From Manual to Automatic

**Before:**
```python
class HouseholdEntity:
    async def add_member(self, user: User):
        household = await self.household_service.get(...)
        # ... business logic ...
        household.record_activity()  # Manual call
```

**After (Option 1 - Decorator):**
```python
class HouseholdEntity:
    @tracks_activity
    async def add_member(self, user: User):
        household = await self.household_service.get(...)
        # ... business logic ...
        # Activity tracked automatically!
```

**After (Option 2 - Configuration):**
```python
class Household(ActorPattern):
    class Pattern:
        activity_triggers = ["add_member"]

    async def add_member(self, user: User):
        # Activity tracked automatically!
```

## Best Practices

1. **Choose the Right Approach:**
   - Use decorators for fine-grained control over specific methods
   - Use Pattern configuration for consistent tracking across entity types
   - Use event-driven for complex business event scenarios

2. **Combine Approaches:**
   ```python
   class User(ActorPattern):
       class Pattern:
           # Automatic tracking for standard events
           activity_triggers = ["created", "updated"]

       @tracks_activity(activity_type="login")
       def record_login(self):
           """Specific tracking for login events."""
           self.last_login = datetime.now(UTC)
   ```

3. **Activity vs Change Tracking:**
   - Activity tracking: User interactions, business events
   - Change tracking: Field modifications, audit trail
   - Both can be enabled simultaneously

4. **Performance Considerations:**
   - Activity tracking has minimal overhead (<10% on operations)
   - Events are emitted asynchronously to avoid blocking
   - Consider event retention policies for high-volume systems

## Backward Compatibility

All existing code continues to work:
- Manual `record_activity()` calls remain functional
- Entities without configuration can still manually track
- No breaking changes to existing ActorPattern functionality

## Configuration Reference

```python
class MyActor(ActorPattern):
    class Pattern:
        # Basic configuration
        entity = "my_actor"
        reference_prefix = "MA"

        # Activity tracking triggers
        activity_triggers = [
            # Method name triggers
            "important_action",
            "status_changed",

            # SQLAlchemy event triggers
            "created",     # after_insert
            "updated",     # after_update
            "deleted",     # after_delete
        ]

        # Optional: Track all entity modifications as activity
        track_activity_on_events = True  # Default: False
```

## Testing

```python
import pytest
from pattern_stack.atoms.patterns import ActorPattern, tracks_activity

class TestUser(ActorPattern):
    class Pattern:
        activity_triggers = ["action_performed"]

    @tracks_activity
    def decorated_action(self):
        pass

    def action_performed(self):
        pass

def test_activity_tracking():
    user = TestUser(display_name="Test", actor_type="user")
    initial_count = user.activity_count

    # Test decorator tracking
    user.decorated_action()
    assert user.activity_count == initial_count + 1

    # Test configuration tracking
    user.action_performed()
    assert user.activity_count == initial_count + 2

    # Test manual tracking still works
    user.record_activity()
    assert user.activity_count == initial_count + 3
```

## Best Practices and Performance Considerations

### Memory Management

Activity events are stored based on the `change_retention` configuration. For high-activity entities:

```python
class HighActivityActor(ActorPattern):
    class Pattern:
        # Limit retention for high-volume entities
        change_retention = "30d"  # Keep events for 30 days only

        # Or disable change tracking entirely while keeping activity tracking
        track_changes = False  # Still tracks last_activity_at and activity_count
```

### Performance Optimizations

The framework includes several performance optimizations:

1. **Signature Caching**: Function signatures are cached to avoid repeated introspection
2. **Fast Path Optimization**: Common cases (e.g., `self` parameter) bypass expensive operations
3. **Thread Safety**: Concurrent activity tracking setup is protected by locks

### Monitoring and Observability

Monitor activity tracking health using built-in hooks:

```python
from pattern_stack.atoms.patterns import (
    add_activity_monitoring_hook,
    get_activity_metrics
)

# Add custom monitoring
def activity_monitor(success: bool, details: str):
    if not success:
        logger.error(f"Activity tracking failed: {details}")
        # Send to monitoring service
        metrics.increment("activity_tracking.failures")

add_activity_monitoring_hook(activity_monitor)

# Check metrics
metrics = get_activity_metrics()
print(f"Successes: {metrics['successes']}, Failures: {metrics['failures']}")
```

### Error Handling

Activity tracking failures are handled gracefully:
- Automatic retry with exponential backoff (up to 3 attempts)
- Failed events are logged but don't break the main operation
- Monitoring hooks are called for both successes and failures

### Configuration Validation

The framework validates activity trigger configurations and warns about issues:

```python
class Actor(ActorPattern):
    class Pattern:
        activity_triggers = ["nonexistent_method"]  # Will log a warning
```

Warning output:
```
WARNING: Activity triggers configured but no matching methods found in Actor: nonexistent_method
```

### Thread Safety

Activity tracking setup is thread-safe and uses double-check locking:

```python
# Safe to call from multiple threads
Actor._setup_activity_tracking()  # Only sets up once
```

### Async/Sync Context Handling

The framework automatically detects and handles both async and sync contexts:

```python
# Both work correctly
@tracks_activity
async def async_method(self):
    await some_async_operation()

@tracks_activity
def sync_method(self):
    some_sync_operation()
```

## Future Enhancements

The Pattern configuration will eventually support full molecular-level relationship definitions:

```python
class Pattern:
    # Future: Define relationships and their effects
    business_events = {
        "member_added": {
            "tracks_activity": True,
            "emits": "HouseholdMemberAddedEvent",
            "updates": ["member_count"],
            "invalidates_cache": ["member_list"],
        }
    }
```

This will enable automatic generation of molecule-layer business logic based on pattern configuration.

### Planned Improvements

- **Cache Atom Integration**: Replace LRU cache with centralized cache atom (see [BE-72](https://linear.app/dugsapps/issue/BE-72))
- **Lock Manager Pattern**: Centralized lock management for better maintainability (see [BE-73](https://linear.app/dugsapps/issue/BE-73))
- **Metrics Integration**: Built-in metrics collection and reporting
- **Distributed Tracing**: Activity tracking across service boundaries
