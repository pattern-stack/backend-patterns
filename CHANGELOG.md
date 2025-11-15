# Changelog

All notable changes to Pattern Stack will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

#### Event System Auto-Configuration (v1.0)

- **Zero-Configuration Event System**: Events now work out of the box with automatic backend selection
  - Auto-selects database backend in production environments
  - Auto-selects memory backend for testing and development
  - Lazy initialization with singleton pattern for optimal performance
  - No configuration required for standard use cases

- **Comprehensive Event Documentation**:
  - [Quick Start Guide](./docs/events/quickstart.md) - Get started in under 5 minutes
  - [Configuration Guide](./docs/events/configuration.md) - Complete configuration reference
  - [Troubleshooting Guide](./docs/events/troubleshooting.md) - Common issues and solutions
  - [FastAPI Integration](./docs/api/integrations/fastapi.md) - Application factory reference
  - [Architecture Overview](./docs/architecture/event-system.md) - Technical architecture details

- **EventStoreConfig Helper**: Simplified configuration for testing and production
  ```python
  # Testing
  EventStoreConfig.configure_for_testing(publish_to_bus=True)

  # Production
  EventStoreConfig.configure_for_production(database_url="...", publish_to_bus=True)
  ```

- **Intent Methods**: Semantic methods for clear event emission
  - `event_system.notify(event)` - Store AND broadcast
  - `event_system.audit(event)` - Store only (audit trail)
  - `event_system.broadcast(event)` - Broadcast only (ephemeral)

- **Hierarchical Behavior Control**: Configure event behavior at three levels
  1. Explicit parameters (highest priority)
  2. Pattern-level configuration (middle priority)
  3. Global category defaults (lowest priority)

- **Performance Optimizations**:
  - LRU cache for pattern behavior lookups (256 entry cache)
  - Lazy initialization to defer backend creation
  - Fire-and-forget event emission (non-blocking)
  - Efficient database indexes for event queries

### Changed

- **README.md**: Added event system quick start example and updated feature list
- **Event System**: Now uses auto-configuration instead of requiring manual setup
- **Testing**: Tests automatically use memory backend for fast, isolated execution

### Technical Details

**Components**:
- `pattern_stack.atoms.shared.events.factory` - Auto-configuration factory with lazy initialization
- `pattern_stack.atoms.shared.events.system` - Unified EventSystem with intent methods
- `pattern_stack.atoms.shared.events.backends` - Database and memory backend implementations

**Settings**:
- `EVENT_BACKEND` - Backend selection ("database" or "memory", default: "database")
- `EVENT_PUBLISH_TO_BUS` - Enable/disable EventBus integration (default: True)
- `EVENT_MEMORY_MAX_EVENTS` - Max events for memory backend (default: 10000)

**Related Issues**:
- BE-147: Epic for parallel worktrees and documentation updates
- BE-148: Lazy auto-configuration implementation
- BE-149: Validation and logging enhancements
- BE-150: FastAPI integration helpers
- BE-151: Testing improvements (assumed)
- BE-152: Performance optimizations (assumed)
- BE-153: Documentation updates (this release)

---

## [0.1.0] - 2024-XX-XX

### Added

- Initial Pattern Stack framework release
- Atomic Architecture v2.1 implementation
- Core patterns: BasePattern, CatalogPattern, ActorPattern, EventPattern, CategoricalPattern, RelationalPattern
- Field abstraction for clean model definitions
- FastAPI application factory (`create_app()`)
- Cache subsystem with memory and Redis backends
- Event system with EventStore and EventBus
- Testing framework with fixtures and factories
- Database layer with SQLAlchemy 2.0+ support
- Security module with JWT and password hashing
- API utilities (pagination, responses, exceptions)
- Configuration management with Pydantic Settings

### Documentation

- CLAUDE.md - Development guide for Claude Code
- README.md - Project overview and quick start
- FIELD_ABSTRACTION.md - Field system documentation
- FIELD_MIGRATION_GUIDE.md - Migration from SQLAlchemy
- Example applications (finance_tracker)

---

[Unreleased]: https://github.com/pattern-stack/backend-patterns/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/pattern-stack/backend-patterns/releases/tag/v0.1.0
