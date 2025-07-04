# Spec: Event System Foundation

## Overview
Implement the base event system in atoms/shared/events that serves as both application messaging and analytics foundation.

## Acceptance Criteria

### 1. Base Event Types
- [ ] Create `DomainEvent` base class with all required fields
- [ ] Create `EventMetadata` class for analytics context
- [ ] Implement proper Pydantic validation and descriptions
- [ ] Add examples in docstrings and schema

### 2. Event Bus Implementation
- [ ] Create `EventBus` class for publishing/subscribing
- [ ] Support both sync and async handlers
- [ ] Implement error isolation (one handler failure doesn't affect others)
- [ ] Add logging for all published events
- [ ] Create global event bus instance with setup function

### 3. Event Builders
- [ ] Create `EventBuilder` class with static methods for common patterns
- [ ] Implement `entity_event()` for single entity events
- [ ] Implement `bulk_event()` for bulk operations
- [ ] Implement `relationship_event()` for entity relationships
- [ ] Add validation to prevent domain mixing

### 4. Request Context
- [ ] Create `RequestContext` class to carry metadata through layers
- [ ] Implement `to_event_metadata()` method
- [ ] Support both authenticated and anonymous contexts
- [ ] Include session tracking and analytics fields

## Implementation Details

### File Structure
```
atoms/
  shared/
    __init__.py
    events/
      __init__.py
      types.py         # DomainEvent, EventMetadata
      bus.py           # EventBus implementation
      builders.py      # Event builder patterns
      context.py       # RequestContext
```

### Key Design Decisions
1. **Global Pattern**: Use global event bus for simplicity
2. **Type Safety**: All events inherit from DomainEvent
3. **Domain Purity**: Enforce single entity type per event
4. **Analytics Ready**: Include all Segment-like tracking fields

## Testing Requirements

### Unit Tests
```
__test__/
  atoms/
    shared/
      events/
        test_types.py
        test_bus.py
        test_builders.py
        test_context.py
```

### Test Coverage
- [ ] Event validation (domain boundaries)
- [ ] Event bus publishing/subscribing
- [ ] Error handling and isolation
- [ ] Builder pattern validation
- [ ] Context propagation
- [ ] Metadata generation

### Example Tests
```python
def test_domain_event_enforces_single_entity():
    """Events cannot mix domains."""
    
def test_event_metadata_includes_analytics():
    """Metadata has all tracking fields."""
    
def test_event_bus_isolates_handler_errors():
    """One handler error doesn't break others."""
    
def test_builder_prevents_domain_mixing():
    """Builder validates domain purity."""
```

## Dependencies
- pydantic>=2.0
- python-dateutil
- uuid (stdlib)
- typing (stdlib)
- logging (stdlib)

## Success Metrics
- [ ] 100% test coverage
- [ ] All events validate domain boundaries
- [ ] Analytics fields properly captured
- [ ] No performance regression with event publishing
- [ ] Clear documentation and examples

## Notes
- This is the foundation for the entire analytics pipeline
- Events will be used by features, molecules, and organisms
- Must be extensible for application-specific events
- Consider performance implications of validation