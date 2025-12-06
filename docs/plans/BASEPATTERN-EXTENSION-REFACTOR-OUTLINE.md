# BasePattern Extension Architecture - Refactor Outline

> **Status**: Planning (Placeholder)
> **Author**: Claude + Dug
> **Date**: 2025-12-06
> **Context**: Prerequisite for event-sourced sync (SYNC-008)

## Overview

This document outlines the refactor of BasePattern to use an extension-based architecture. Currently, BasePattern handles multiple concerns directly (field processing, change tracking, etc.). The refactor extracts these into modular extensions that can be selectively enabled and configured.

**Note**: This is a lightweight placeholder. The detailed implementation plan will be developed separately.

## Goals

1. **Modularity**: Extract existing BasePattern functionality into discrete extensions
2. **Non-breaking**: Maintain backward compatibility - all existing code continues to work
3. **Extensibility**: Enable new capabilities (like sync events) via extensions without modifying core
4. **Testability**: Each extension can be tested in isolation

## Architecture Concepts

### Extension Base Class

```python
# pattern_stack/atoms/patterns/extensions/base.py

class PatternExtension(ABC):
    """Base class for pattern extensions."""

    def __init__(self, pattern_class: type["BasePattern"]) -> None:
        """Initialize extension for a specific pattern class."""
        self.pattern_class = pattern_class

    @abstractmethod
    def setup_class(self) -> None:
        """Called during pattern class creation (__init_subclass__)."""
        pass

    def setup_instance(self, instance: "BasePattern") -> None:
        """Called during pattern instance creation (__init__)."""
        pass
```

### Extension Orchestration

BasePattern's `__init_subclass__` will:
1. Initialize an extensions registry for the class
2. Load and configure extensions based on Pattern config
3. Call `setup_class()` on each extension
4. Extensions add fields, methods, event listeners, etc.

## Extensions to Extract

### 1. FieldsExtension

**Current location**: Embedded in BasePattern
**Responsibility**: Transform Field instances into SQLAlchemy columns
**Always enabled**: Yes (core functionality)

Key logic to extract:
- Field instance detection and transformation
- `__pattern_field_types__` and `__pattern_field_info__` population
- `field_defaults` processing

### 2. ChangesExtension

**Current location**: BasePattern event listeners
**Responsibility**: Track field changes and emit change events
**Configurable via**: `Pattern.track_changes`, `Pattern.track_changes_fields`, `Pattern.track_changes_exclude`

Key logic to extract:
- SQLAlchemy `before_update`/`after_update` listeners
- Change detection and `_pending_changes` storage
- Change event emission to SystemEvent

### 3. SyncExtension (New)

**Purpose**: Enable event-sourced sync capabilities
**Configurable via**: `Pattern.sync_mode = "events"`
**Dependencies**: Notification subsystem

Key functionality:
- Add `emit_sync_event()` class method
- Add `get_event_history()` class method
- Integrate with notification backends for broadcasting

## Folder Reorganization

### Before
```
pattern_stack/atoms/patterns/
├── base.py           # All logic in one file
├── fields.py
├── catalog.py
├── actor.py
└── ...
```

### After
```
pattern_stack/atoms/patterns/
├── base.py                    # Orchestrates extensions
├── extensions/                # New directory
│   ├── __init__.py
│   ├── base.py               # PatternExtension ABC
│   ├── fields.py             # Field processing
│   ├── changes.py            # Change tracking
│   └── sync.py               # Event emission (for SYNC-008)
├── fields.py
├── catalog.py
├── actor.py
└── ...
```

## Migration Approach

### Phase 1: Create Extension Infrastructure
- Implement `PatternExtension` base class
- Add extension registry to BasePattern
- No functional changes - infrastructure only

### Phase 2: Extract FieldsExtension
- Move field processing logic to FieldsExtension
- Ensure existing tests pass unchanged
- This extension is always enabled

### Phase 3: Extract ChangesExtension
- Move change tracking logic to ChangesExtension
- Conditional loading based on `Pattern.track_changes`
- Verify change event emission still works

### Phase 4: Add SyncExtension
- Implement sync event emission
- Conditional loading based on `Pattern.sync_mode = "events"`
- Integration point for notification subsystem

## Backward Compatibility

**Critical requirement**: No breaking changes to existing applications.

All current BasePattern functionality must work identically:
- Field processing operates the same way
- Change tracking behavior unchanged
- Pattern subclasses work without modification
- Existing tests pass without changes

Extensions are an internal refactor - external API remains stable.

## Testing Strategy

### Extension Tests
- Unit tests for each extension in isolation
- Mock PatternExtension dependencies
- Test setup_class() and setup_instance() hooks

### Integration Tests
- Verify BasePattern + extensions = same behavior as before
- Test extension combinations (e.g., Changes + Sync)
- Ensure no performance regressions

### Regression Tests
- Run entire existing test suite
- All tests must pass without modification
- No new test failures introduced

## Success Criteria

- [ ] Extension architecture implemented
- [ ] FieldsExtension extracted and working
- [ ] ChangesExtension extracted and working
- [ ] SyncExtension implemented (for SYNC-008)
- [ ] All existing tests pass unchanged
- [ ] Test coverage maintained or improved
- [ ] No performance regressions
- [ ] Documentation updated

## Dependencies

**Required by**:
- Event-sourced sync implementation (SYNC-008)
- Future pattern capabilities (audit logging, validation, etc.)

**Depends on**:
- None (foundational refactor)

## Timeline

**Estimate**: 2-3 weeks

- Week 1: Extension infrastructure + FieldsExtension
- Week 2: ChangesExtension + comprehensive testing
- Week 3: SyncExtension + integration testing

## Open Questions

1. **Extension ordering**: If multiple extensions modify the same class attributes, how do we ensure correct order?
   - Recommendation: Define explicit ordering in BasePattern or add dependency declarations to extensions

2. **Extension configuration**: Should extensions have their own config classes, or rely on Pattern config?
   - Recommendation: Use Pattern config initially, add extension-specific config if needed

3. **Extension discovery**: Should extensions be auto-discovered from the extensions/ directory?
   - Recommendation: Explicit registration initially, add auto-discovery if useful

## Next Steps

This outline provides the foundation. The detailed implementation plan will include:
- Complete code examples for each extension
- Detailed migration steps
- Comprehensive test plans
- Performance benchmarks
- Documentation updates

**Action**: Develop detailed implementation plan when ready to execute.

## References

- Event-sourced sync plan: `/Users/dug/pattern-stack-workspace/sync-patterns/docs/plans/EVENT-SYNC-IMPLEMENTATION-PLAN.md`
- Current BasePattern: `backend-patterns/pattern_stack/atoms/patterns/base.py`
- Cache subsystem (reference pattern): `backend-patterns/pattern_stack/atoms/cache/`
