# Epic: Logging: Architecture & Design

## Metadata
- **Issue**: `BE-123`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-10-30
- **Session**: `2025-10-30_generate-spec_be-123_4d1362`

## Issue Context

### Problem Statement
Pattern Stack has excellent logging infrastructure (`pattern_stack/atoms/shared/logging.py`) with structured JSON logging, context propagation, and async support. However, logging adoption is highly inconsistent:

- Only 31% of codebase has logging coverage
- Critical event system uses print() statements instead of logging
- No consistent strategy for WHAT to log, WHEN to log, or HOW to structure logs
- Features layer (services) has zero logging
- API endpoints have no entry/exit logging

Before implementing logging across the framework, we need to establish a **comprehensive logging architecture** that aligns with Pattern Stack's Atomic Architecture patterns.

### Solution Approach
Design a **declarative logging architecture** that mirrors Pattern Stack's existing patterns:

1. Research existing patterns - Analyze EventPattern, BasePattern, ContextVar usage
2. Design declarative logging - Configure logging in Pattern class (like `emit_state_transitions`)
3. Define layer responsibilities - What logs at Atoms vs Features vs Organisms
4. Establish canonical structure - Standardized log event format with required fields
5. Create documentation - Architecture docs, ADRs, best practices guide

This epic produces **design artifacts only** - no implementation. Implementation happens in subsequent epics.

### Success Criteria
- Logging architecture document completed (`docs/architecture/LOGGING-ARCHITECTURE.md`)
- Architecture decision record created (`docs/architecture/decisions/002-logging-strategy.md`)
- Best practices guide completed (`docs/guides/development/LOGGING-BEST-PRACTICES.md`)
- Prototype LoggingPattern/LoggingMixin working and tested
- Team alignment on logging strategy (WHERE/WHEN/WHAT/HOW/WHY)
- Clear plan for implementation in subsequent phases

### User Impact
This provides the foundation for comprehensive, consistent logging across Pattern Stack, enabling:
- Better debugging and troubleshooting
- Production monitoring and observability
- Performance analysis and optimization
- Audit trails and compliance

## Codebase Analysis

### Relevant Patterns

#### 1. Declarative Configuration Pattern
Pattern Stack uses declarative configuration via `Pattern` inner class:

```python
# pattern_stack/atoms/patterns/base.py:86-91
class MyPattern(BasePattern):
    class Pattern:
        entity = "my_entity"
        features = ["audit", "validation"]
        track_changes = True
        emit_state_transitions = True
```

**Logging should follow this pattern:**
```python
class Pattern:
    log_config = {
        "enabled": True,
        "level": "INFO",
        "on_create": True,
        "on_update": ["price", "status"],
        "on_delete": True
    }
```

#### 2. ContextVar for Async-Safe Context Propagation
Pattern Stack uses `contextvars` for async-safe user tracking:

```python
# pattern_stack/atoms/patterns/context.py:18
_current_user_id: ContextVar[UUID | None] = ContextVar("current_user_id", default=None)

# pattern_stack/atoms/shared/logging.py:23-25
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
user_id_var: ContextVar[str | None] = ContextVar("user_id", default=None)
trace_id_var: ContextVar[str | None] = ContextVar("trace_id", default=None)
```

**Logging should leverage existing ContextVars** and potentially add:
- `operation_id_var`: Track specific operations (create, update, delete, query)
- `correlation_id_var`: Link related operations across layers
- `entity_context_var`: Store entity type + ID for all logs in scope

#### 3. Event System Integration
Pattern Stack has a comprehensive event system:

```python
# pattern_stack/atoms/shared/events/types.py
class EventCategory(str, Enum):
    CHANGE = "change"       # Field value changes
    STATE = "state"         # State transitions
    BUSINESS = "business"   # Custom domain events
```

**Logging should integrate with events:**
- Logs can trigger events for audit trails
- Events can trigger logs for debugging
- Shared structured data format

#### 4. Progressive Enhancement Philosophy
Pattern Stack emphasizes progressive enhancement (see `docs/FIELD_ABSTRACTION.md`):

**Level 1: Basic**
```python
name = Field(str)  # Minimal
```

**Level 2: Common Constraints**
```python
email = Field(str, required=True, unique=True, max_length=320)
```

**Level 3: Advanced**
```python
priority = Field(int, required=True, min=1, max=5, default=3, description="...")
```

**Logging should follow same progression:**
- Level 1: Just turn logging on (`log_enabled=True`)
- Level 2: Configure what to log (`log_on=["create", "update"]`)
- Level 3: Fine-grained control (log levels, field selection, custom formatters)

### Similar Implementations

#### BasePattern Change Tracking
`pattern_stack/atoms/patterns/base.py:931-1006` implements automatic change tracking:

```python
@classmethod
def _setup_change_tracking(cls) -> None:
    """Set up SQLAlchemy event listeners for change tracking."""

    @event.listens_for(cls, "before_update")
    def detect_changes(mapper, connection, target):
        # Detect field changes

    @event.listens_for(cls, "after_update")
    def emit_change_events(mapper, connection, target):
        # Emit change events
```

**Logging can use same pattern:**
- SQLAlchemy event listeners for CRUD operations
- Automatic logging based on Pattern configuration
- Consistent with existing framework patterns

#### EventPattern State Transitions
`pattern_stack/atoms/patterns/event.py:273-316` shows declarative event emission:

```python
# Check for configuration
emit_state_transitions = getattr(pattern_config, "emit_state_transitions", True)

if emit_state_transitions:
    self._emit_state_event_sync(old_state, new_state)
```

**Logging should use same conditional emission:**
```python
log_state_transitions = getattr(pattern_config, "log_state_transitions", True)

if log_state_transitions:
    self._log_state_transition(old_state, new_state)
```

#### ContextLogger Wrapper
`pattern_stack/atoms/shared/logging.py:95-149` implements context-aware logging:

```python
class ContextLogger:
    """Logger wrapper that includes context variables."""

    def _log(self, level: int, msg: str, *args, **kwargs):
        extra = kwargs.get("extra", {})

        # Add context variables to extra
        if request_id := request_id_var.get():
            extra["request_id"] = request_id
        # ...
```

**Architecture should standardize context enrichment** for all framework logs.

### Architectural Constraints

#### 1. Atomic Architecture Layers
Pattern Stack follows strict layer separation (from `CLAUDE.md`):

**Atoms Layer** (`pattern_stack/atoms/`)
- Foundation building blocks, domain-agnostic
- Can only import from other atoms
- **Logging Role**: Infrastructure logging, framework events

**Features Layer** (`pattern_stack/features/`)
- Data services for specific models/tables
- Can only import from atoms (never other features)
- **Logging Role**: CRUD operation logging, data validation errors

**Molecules Layer** (`pattern_stack/molecules/`)
- Domain entities & orchestration
- Can import from features and atoms
- **Logging Role**: Business logic, cross-service orchestration

**Organisms Layer** (`pattern_stack/organisms/`)
- User interfaces (API, CLI, MCP)
- Can import from all lower layers
- **Logging Role**: Entry/exit points, request/response logging

**Constraint**: Logging implementation must respect unidirectional dependencies.

#### 2. Type Safety Requirement
From `CLAUDE.md`: "Type hints throughout (enforced by MyPy)"

All logging interfaces must be fully type-hinted:
```python
def log_operation(
    operation: str,
    entity_id: UUID,
    metadata: dict[str, Any] | None = None,
    level: int = logging.INFO
) -> None:
    ...
```

#### 3. Async-First Design
Pattern Stack is async-first. Logging must:
- Work in both sync and async contexts
- Not block async operations
- Use ContextVars for async-safe context

#### 4. Configuration via Settings
Pattern Stack uses Pydantic settings (`pattern_stack/atoms/config/settings.py`):

```python
class Settings(BaseSettings):
    # Existing logging settings
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # New logging settings to add
    PATTERN_LOG_ENABLED: bool = True
    PATTERN_LOG_LEVEL: str = "INFO"
    FEATURE_LOG_ENABLED: bool = True
    API_LOG_REQUESTS: bool = True
```

## Implementation Plan

### Phase 1: Research & Analysis (Sub-Issue BE-121)
**Goal**: Deep understanding of existing patterns and requirements

**Tasks**:
1. **Analyze existing logging infrastructure**
   - File: `pattern_stack/atoms/shared/logging.py`
   - Document: What works well, what's missing
   - Output: Section in architecture doc

2. **Study Pattern configuration patterns**
   - Files: `pattern_stack/atoms/patterns/base.py`, `event.py`
   - Focus: How `emit_state_transitions`, `track_changes` work
   - Output: Design pattern to follow

3. **Review event system integration**
   - Files: `pattern_stack/atoms/shared/events/`
   - Identify: Opportunities for logging/event synergy
   - Output: Integration strategy

4. **Survey each architecture layer**
   - Atoms: What framework events to log?
   - Features: What data operations to log?
   - Molecules: What business logic to log?
   - Organisms: What entry/exit points to log?
   - Output: Layer-specific logging requirements

5. **Research industry best practices**
   - OpenTelemetry standards
   - Structured logging formats
   - Correlation ID patterns
   - Output: Best practices to adopt

### Phase 2: Architecture Design (Sub-Issue BE-122)
**Goal**: Complete logging architecture specification

**Tasks**:
1. **Design declarative logging configuration**
   ```python
   class Pattern:
       log_config: LogConfig = LogConfig(
           enabled=True,
           level="INFO",
           on_create=True,
           on_update=["price", "status"],  # Specific fields
           on_delete=True,
           on_query=False,
           include_fields=["id", "state", "created_at"],
           correlation_id=True
       )
   ```
   - File: New `pattern_stack/atoms/patterns/logging_config.py`
   - Test: `pattern_stack/__tests__/atoms/patterns/test_logging_config.py`

2. **Define standard log event structure**
   ```python
   @dataclass
   class LogEvent:
       timestamp: datetime
       level: str
       logger: str
       message: str
       # Standard context
       request_id: str | None
       user_id: UUID | None
       correlation_id: str | None
       operation: str | None  # create, update, delete, query
       # Entity context
       entity_type: str | None
       entity_id: UUID | None
       # Layer context
       layer: str  # atoms, features, molecules, organisms
       component: str  # service, repository, api, etc.
       # Additional data
       metadata: dict[str, Any]
       duration_ms: float | None
       error: dict[str, Any] | None
   ```
   - File: New `pattern_stack/atoms/shared/logging/events.py`
   - Aligns with existing EventData structure

3. **Design layer-specific logging strategies**

   **Atoms Layer**:
   - Framework initialization and shutdown
   - Infrastructure errors (DB connection, cache failures)
   - Performance metrics (query times, cache hit rates)
   - Example: `logger.info("Cache initialized", backend="redis", max_size=1000)`

   **Features Layer**:
   - CRUD operation start/complete
   - Validation errors
   - Data transformation steps
   - Example: `logger.info("User created", user_id=..., email=...)`

   **Molecules Layer**:
   - Business operation start/complete
   - Cross-service orchestration
   - Business rule violations
   - Example: `logger.info("Order placement started", order_id=..., items=5)`

   **Organisms Layer**:
   - HTTP request/response (FastAPI middleware)
   - CLI command execution
   - MCP operation handling
   - Example: `logger.info("API request", method="POST", path="/users", status=201)`

4. **Design LoggingMixin/LoggingPattern**

   **Option A: Mixin**
   ```python
   class LoggingMixin:
       """Mixin to add logging to patterns."""

       @classmethod
       def _setup_logging(cls) -> None:
           """Set up logging based on Pattern.log_config."""

       def _log_operation(self, operation: str, **metadata) -> None:
           """Log an operation on this entity."""
   ```

   **Option B: Decorator**
   ```python
   @log_operation("create")
   async def create(self, data: CreateSchema) -> Model:
       ...
   ```

   **Recommendation**: Both - Mixin for patterns, decorators for services

5. **Design correlation ID propagation**
   - New ContextVar: `correlation_id_var`
   - Automatic generation at entry points
   - Propagation through all layers
   - Integration with request_id, trace_id

6. **Design integration with event system**
   - Logs can optionally emit events
   - Events can optionally trigger logs
   - Shared structured format
   - Configuration: `log_emit_events=True`

### Phase 3: Documentation (Sub-Issue BE-119)
**Goal**: Comprehensive documentation of logging architecture

**Tasks**:
1. **Create `docs/architecture/` directory structure**
   ```
   docs/
     architecture/
       LOGGING-ARCHITECTURE.md
       decisions/
         001-atomic-architecture.md (existing)
         002-logging-strategy.md (new)
   ```

2. **Write `docs/architecture/LOGGING-ARCHITECTURE.md`**

   **Sections**:
   - **Overview**: Why logging matters, architecture goals
   - **Core Concepts**: Log events, context, correlation, layers
   - **Architecture Components**:
     - Logging infrastructure (existing)
     - Declarative configuration (new)
     - Context propagation (enhanced)
     - Event integration (new)
   - **Layer Responsibilities**: What each layer logs
   - **Standard Log Structure**: LogEvent format
   - **Configuration Options**: All Pattern.log_config options
   - **Integration Points**: Events, context, settings
   - **Performance Considerations**: Async, buffering, sampling
   - **Security Considerations**: PII, sensitive data
   - **Implementation Phases**: Roadmap to full adoption

   **Length**: ~2000-3000 words
   **Style**: Technical, comprehensive, with code examples
   **Reference**: Follow structure of `docs/FIELD_ABSTRACTION.md`

3. **Write `docs/architecture/decisions/002-logging-strategy.md`**

   **ADR Format** (Architecture Decision Record):
   ```markdown
   # ADR 002: Declarative Logging Strategy

   ## Status
   Proposed

   ## Context
   [Problem statement from issue]

   ## Decision
   [What we decided]

   ## Consequences
   ### Positive
   - ...

   ### Negative
   - ...

   ## Alternatives Considered
   1. Imperative logging (rejected - not consistent with Pattern Stack)
   2. Decorator-only approach (rejected - less declarative)
   3. ...
   ```

   **Length**: ~1000-1500 words
   **Style**: Structured ADR format
   **Reference**: Standard ADR template

4. **Write `docs/guides/development/LOGGING-BEST-PRACTICES.md`**

   **Sections**:
   - **When to Log**: Guidelines for each layer
   - **What to Log**: Required vs optional fields
   - **How to Log**: Code examples for common scenarios
   - **Log Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL usage
   - **Structured Data**: Using metadata effectively
   - **Performance**: Avoiding expensive operations in logs
   - **Security**: Handling sensitive data
   - **Testing**: Verifying logging behavior
   - **Common Patterns**:
     - Entry/exit logging
     - Error logging
     - Performance logging
     - Audit logging
   - **Anti-Patterns**: What NOT to do

   **Length**: ~1500-2000 words
   **Style**: Practical, example-heavy
   **Reference**: Follow structure of existing guides

5. **Create `docs/guides/` directory if needed**
   ```bash
   mkdir -p docs/guides/development
   ```

6. **Update existing documentation**
   - Add logging section to `CLAUDE.md`
   - Reference logging arch in `README.md`
   - Link from `docs/LINEAR_FIELD_PROJECT.md`

### Phase 4: Prototype & Validation
**Goal**: Working prototype to validate architecture

**Tasks**:
1. **Implement LogConfig**
   - File: `pattern_stack/atoms/patterns/logging_config.py`
   - Pydantic model for validation
   - Tests: `pattern_stack/__tests__/atoms/patterns/test_logging_config.py`

2. **Implement LogEvent**
   - File: `pattern_stack/atoms/shared/logging/events.py`
   - Dataclass with full type hints
   - JSON serialization support
   - Tests: `pattern_stack/__tests__/atoms/shared/test_logging_events.py`

3. **Implement LoggingMixin**
   - File: `pattern_stack/atoms/patterns/mixins.py` (extend existing)
   - `_setup_logging()` class method
   - `_log_operation()` instance method
   - Tests: `pattern_stack/__tests__/atoms/patterns/test_logging_mixin.py`

4. **Create correlation ID infrastructure**
   - File: `pattern_stack/atoms/shared/logging/context.py`
   - New ContextVar: `correlation_id_var`
   - Helper functions: `set_correlation_id()`, `get_correlation_id()`
   - Auto-generation utilities
   - Tests: `pattern_stack/__tests__/atoms/shared/test_logging_context.py`

5. **Prototype integration with BasePattern**
   - Modify: `pattern_stack/atoms/patterns/base.py`
   - Add: `_setup_logging()` call in `__init_subclass__`
   - Add: Event listeners for CRUD if `log_config.enabled`
   - Tests: Extend `test_base_pattern.py`

6. **Create example pattern with logging**
   ```python
   # examples/logging_example.py
   class Product(CatalogPattern):
       class Pattern:
           entity = "product"
           log_config = LogConfig(
               enabled=True,
               on_create=True,
               on_update=["price", "stock"],
               include_fields=["id", "name", "price"],
               level="INFO"
           )

       # Fields...
   ```

7. **Validate prototype**
   - Test manual logging
   - Test automatic logging
   - Test context propagation
   - Test correlation IDs
   - Performance testing (minimal overhead)

## Detailed Task Breakdown

### Task 1: Analyze Existing Logging Infrastructure

**File**: Research task (no code changes)

**Action**: Deep analysis of `pattern_stack/atoms/shared/logging.py`

**Implementation Guidance**:
Document in architecture doc:
- ✅ What works well:
  - JSONFormatter for structured logging
  - ContextLogger for automatic context injection
  - ContextVar usage for async-safety
  - LoggingContext manager for scoped context
  - Integration with structlog
- ❌ What's missing:
  - No declarative configuration
  - No automatic logging for patterns
  - No layer-specific guidance
  - No correlation ID support
  - No integration with event system
  - No performance metrics

**Reference**: `pattern_stack/atoms/shared/logging.py:1-313`

**Tests**: N/A (documentation task)

---

### Task 2: Design Declarative Configuration

**File**: `pattern_stack/atoms/patterns/logging_config.py` (new)

**Action**: Create Pydantic model for logging configuration

**Implementation Guidance**:
```python
from pydantic import BaseModel, Field as PydanticField
from typing import Literal


class LogConfig(BaseModel):
    """Declarative logging configuration for patterns."""

    enabled: bool = True
    """Enable logging for this pattern."""

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    """Base log level for this pattern."""

    on_create: bool = True
    """Log entity creation events."""

    on_update: list[str] | Literal["*"] = "*"
    """Fields to log on update. '*' = all fields."""

    on_delete: bool = True
    """Log entity deletion events."""

    on_query: bool = False
    """Log query operations (can be verbose)."""

    include_fields: list[str] | Literal["*"] = ["id"]
    """Fields to include in log metadata."""

    exclude_fields: list[str] = ["password", "token", "secret"]
    """Fields to NEVER log (security)."""

    emit_events: bool = False
    """Also emit events for log operations."""

    correlation_id: bool = True
    """Include correlation ID in logs."""

    performance_tracking: bool = False
    """Track operation duration."""

    class Config:
        frozen = True  # Immutable configuration


# Default configurations for progressive enhancement
LOG_CONFIG_MINIMAL = LogConfig(enabled=True)
LOG_CONFIG_STANDARD = LogConfig(
    enabled=True,
    on_create=True,
    on_update="*",
    on_delete=True
)
LOG_CONFIG_VERBOSE = LogConfig(
    enabled=True,
    level="DEBUG",
    on_create=True,
    on_update="*",
    on_delete=True,
    on_query=True,
    performance_tracking=True
)
```

**Tests**:
- Validate default values
- Test field validation
- Test exclude_fields overrides include_fields
- Test immutability (frozen=True)

---

### Task 3: Define Standard Log Event Structure

**File**: `pattern_stack/atoms/shared/logging/events.py` (new)

**Action**: Create LogEvent dataclass

**Implementation Guidance**:
```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass
class LogEvent:
    """Standard structured log event."""

    # Core fields (always present)
    timestamp: datetime
    level: str  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    logger: str  # Logger name
    message: str  # Human-readable message

    # Context fields (optional)
    request_id: str | None = None
    user_id: UUID | None = None
    correlation_id: str | None = None
    trace_id: str | None = None
    operation: str | None = None  # create, update, delete, query, etc.

    # Entity fields (for pattern operations)
    entity_type: str | None = None
    entity_id: UUID | None = None

    # Architecture layer context
    layer: str | None = None  # atoms, features, molecules, organisms
    component: str | None = None  # service, repository, api, etc.

    # Additional data
    metadata: dict[str, Any] = field(default_factory=dict)
    duration_ms: float | None = None
    error: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        data = {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level,
            "logger": self.logger,
            "message": self.message,
        }

        # Add optional fields if present
        if self.request_id:
            data["request_id"] = self.request_id
        if self.user_id:
            data["user_id"] = str(self.user_id)
        if self.correlation_id:
            data["correlation_id"] = self.correlation_id
        # ... etc

        return data
```

**Reference**: Similar to `pattern_stack/atoms/shared/events/types.py:EventData`

**Tests**:
- Test to_dict() serialization
- Test with minimal fields
- Test with all fields
- Test None handling

---

(Additional tasks follow similar detailed format...)

## File Changes

### Files to Create

#### `docs/architecture/LOGGING-ARCHITECTURE.md`
**Why**: Primary architecture documentation

**Structure**:
- Overview and goals
- Core concepts
- Architecture components
- Layer responsibilities
- Standard log structure
- Configuration options
- Integration points
- Implementation roadmap

**Lines**: ~400-500
**Complexity**: High (comprehensive architecture doc)

---

#### `docs/architecture/decisions/002-logging-strategy.md`
**Why**: Record architectural decision

**Structure**: Standard ADR format
- Status
- Context
- Decision
- Consequences
- Alternatives

**Lines**: ~150-200
**Complexity**: Medium (structured format)

---

#### `docs/guides/development/LOGGING-BEST-PRACTICES.md`
**Why**: Practical implementation guide

**Structure**:
- When/what/how to log
- Layer-specific guidelines
- Code examples
- Common patterns
- Anti-patterns

**Lines**: ~300-400
**Complexity**: Medium (practical guide)

---

#### `pattern_stack/atoms/patterns/logging_config.py`
**Why**: Declarative configuration model

**Changes**:
- LogConfig Pydantic model
- Default configurations
- Validation logic

**Lines**: ~100-150
**Complexity**: Low-medium

---

#### `pattern_stack/atoms/shared/logging/events.py`
**Why**: Standard log event structure

**Changes**:
- LogEvent dataclass
- Serialization methods
- Helper functions

**Lines**: ~100-150
**Complexity**: Low-medium

---

#### `pattern_stack/atoms/shared/logging/context.py`
**Why**: Correlation ID infrastructure

**Changes**:
- New ContextVars
- Helper functions
- Context managers

**Lines**: ~100-150
**Complexity**: Low-medium

---

### Files to Modify

#### `pattern_stack/atoms/patterns/base.py`
**Why**: Integrate logging setup

**Changes**:
- Import LogConfig
- Call `_setup_logging()` in `__init_subclass__`
- Add SQLAlchemy event listeners if logging enabled
- Add `_log_operation()` helper method

**Lines affected**: ~50-100
**Complexity**: Medium (integration with existing code)

---

#### `pattern_stack/atoms/patterns/mixins.py`
**Why**: Add LoggingMixin

**Changes**:
- New LoggingMixin class
- `_setup_logging()` class method
- `_log_operation()` instance method

**Lines affected**: ~100-150
**Complexity**: Medium

---

#### `CLAUDE.md`
**Why**: Update project documentation

**Changes**:
- Add logging architecture section
- Reference new docs

**Lines affected**: ~20-30
**Complexity**: Low

---

## Testing Strategy

### Documentation Review
No automated tests, but:
1. **Peer review**: Team reviews all docs
2. **Clarity check**: Can new team members understand?
3. **Completeness**: All success criteria addressed?

### Prototype Tests

**File**: `pattern_stack/__tests__/atoms/patterns/test_logging_config.py`

**Test Cases**:
1. **Test default configuration**
   - Create LogConfig with no args
   - Verify defaults

2. **Test field validation**
   - Invalid log level → ValidationError
   - Invalid field types → ValidationError

3. **Test security (exclude_fields)**
   - Password in include_fields but also exclude_fields
   - Verify exclude takes precedence

4. **Test immutability**
   - Try to modify frozen LogConfig
   - Verify raises error

---

**File**: `pattern_stack/__tests__/atoms/shared/test_logging_events.py`

**Test Cases**:
1. **Test LogEvent creation**
   - Minimal fields
   - All fields
   - Optional field combinations

2. **Test serialization**
   - to_dict() produces valid JSON
   - UUIDs converted to strings
   - Timestamps in ISO format

3. **Test None handling**
   - Optional fields with None
   - Empty metadata dict

---

**File**: `pattern_stack/__tests__/atoms/patterns/test_logging_mixin.py`

**Test Cases**:
1. **Test logging setup**
   - Pattern with log_config
   - _setup_logging() called correctly
   - Event listeners registered

2. **Test operation logging**
   - Create operation logged
   - Update operation logged with field changes
   - Delete operation logged

3. **Test context propagation**
   - Correlation ID included
   - User ID included
   - Request ID included

4. **Test performance tracking**
   - duration_ms recorded
   - Minimal overhead (<1ms)

---

**File**: `pattern_stack/__tests__/atoms/shared/test_logging_context.py`

**Test Cases**:
1. **Test correlation ID generation**
   - Auto-generation
   - Manual setting
   - Propagation through calls

2. **Test context isolation**
   - Async safety
   - Nested contexts
   - Context restoration

3. **Test integration with existing context**
   - Works with request_id_var
   - Works with user_id_var
   - All context vars accessible

---

### Edge Cases

1. **Logging disabled**
   - Scenario: `log_config.enabled = False`
   - Expected: No logs emitted, no performance impact
   - Test: Verify zero log calls

2. **Circular logging**
   - Scenario: Logger itself fails and tries to log error
   - Expected: No infinite loop
   - Test: Mock logger failure, verify graceful handling

3. **Large metadata**
   - Scenario: Logging object with 100KB+ metadata
   - Expected: Truncation or warning
   - Test: Log huge object, verify size limits

4. **High frequency logging**
   - Scenario: 10,000 operations/sec with logging enabled
   - Expected: <5% performance overhead
   - Test: Benchmark with/without logging

## Dependencies

### Existing Dependencies Used
- `pydantic`: For LogConfig validation
- `structlog`: Optional enhanced logging
- `pytest`: For testing
- `SQLAlchemy`: For event listeners

### New Dependencies Needed
None - uses existing dependencies

## Validation Commands

Execute these commands to validate implementation:

```bash
# Format code
make format

# Type checking
make typecheck

# Linting
make lint

# Run tests
make test

# Architecture validation
make validate

# Generate documentation (if tooling exists)
make docs
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **ContextVar async safety**
   - Always use ContextVar, never thread-local
   - Test in async context (pytest-asyncio)

2. **Performance sensitivity**
   - Logging is in hot path for all operations
   - Must be fast (<1ms overhead)
   - Consider lazy evaluation: `logger.debug("msg", lazy_value=lambda: expensive_calc())`

3. **Security concerns**
   - Never log passwords, tokens, secrets
   - Sanitize user input in logs
   - Respect GDPR/data privacy

4. **Testing considerations**
   - Use caplog fixture for pytest
   - Mock expensive operations
   - Test both sync and async contexts

5. **Documentation consistency**
   - Use same terminology across all docs
   - Keep examples consistent
   - Cross-reference related sections

### Performance Considerations

1. **Lazy evaluation**
   - Don't construct log messages if level disabled
   - Use lazy lambdas for expensive data

2. **Sampling**
   - For high-frequency operations, consider sampling
   - Log 1 in 100 queries instead of all

3. **Async logging**
   - Consider async log handlers for I/O operations
   - Don't block async operations for logging

### Security Considerations

1. **Sensitive data**
   - `exclude_fields` for passwords, tokens
   - Sanitize user input
   - Hash or truncate IDs if needed

2. **PII (Personally Identifiable Information)**
   - Document what's logged
   - Comply with GDPR, CCPA
   - Provide opt-out mechanisms

3. **Log injection**
   - Sanitize newlines in log messages
   - Prevent log forging attacks

### Future Enhancements

1. **Distributed tracing**
   - OpenTelemetry integration
   - Span context propagation
   - Trace visualization

2. **Log aggregation**
   - Elasticsearch/Kibana
   - Grafana Loki
   - CloudWatch Logs

3. **Alerting**
   - ERROR level → alert
   - Pattern detection (repeated errors)
   - Anomaly detection

4. **Analytics**
   - Operation frequency
   - Performance trends
   - User behavior patterns

## References

### Code References
- `pattern_stack/atoms/shared/logging.py:1-313` - Existing logging infrastructure
- `pattern_stack/atoms/patterns/base.py:86-91` - Pattern configuration example
- `pattern_stack/atoms/patterns/base.py:931-1006` - Change tracking implementation
- `pattern_stack/atoms/patterns/event.py:273-316` - Event emission pattern
- `pattern_stack/atoms/patterns/context.py:18` - ContextVar usage
- `pattern_stack/atoms/shared/events/types.py` - EventData structure

### Documentation
- `docs/FIELD_ABSTRACTION.md` - Progressive enhancement example
- `docs/FIELD_MIGRATION_GUIDE.md` - Migration guide structure
- `docs/activity_tracking.md` - Feature-specific docs
- `CLAUDE.md` - Architecture overview

### External References
- OpenTelemetry Logging Specification
- Structured Logging Best Practices
- Python Logging HOWTO
- 12-Factor App: Logs as Event Streams

## Estimated Effort

**Epic Total**: Large (3-5 days for one developer)

**Breakdown**:
- BE-121 (Research): 0.5-1 day
- BE-122 (Design): 1-2 days
- BE-119 (Documentation): 1-2 days
- Prototype & validation: 0.5-1 day
- Review & iteration: 0.5 day

**Complexity Factors**:
- Comprehensive architecture (touches all layers)
- Extensive documentation requirements
- Prototype implementation
- Team alignment needed

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Next Steps**:
1. Move issue to "Ready" status in Linear
2. Assign to developer
3. Begin with BE-121 (Research)
4. Proceed through sub-issues sequentially
5. Final review after all sub-issues complete
