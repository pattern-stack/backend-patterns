# Shared Atoms Examples

This directory contains comprehensive examples demonstrating the usage of Pattern Stack's shared atoms components.

## Components

### 1. Event System (`events_example.py`)

Demonstrates the async-capable event bus system:

- Creating custom events
- Synchronous and asynchronous event handlers
- Event handler priorities
- Global event handlers (listen to all events)
- Event middleware for processing/filtering
- Error handling in event handlers

**Key Features:**
- Type-safe event definitions
- Async handler support
- Middleware pipeline
- Priority-based handler execution
- Graceful error handling

### 2. Configuration Loader (`config_example.py`)

Shows flexible configuration loading from multiple sources:

- Loading from JSON, YAML, and TOML files
- Environment variable configuration
- Multiple source merging with precedence
- Schema validation (with Pydantic)
- Nested configuration access

**Key Features:**
- Multiple source types (files, env vars, dicts)
- Source precedence and deep merging
- Optional schema validation
- Dot-notation key access
- Type conversion for environment variables

### 3. Structured Logging (`logging_example.py`)

Demonstrates structured logging with context:

- JSON and text format logging
- Request context tracking
- Async logging support
- Exception logging with structured data
- Custom logger configuration

**Key Features:**
- JSON structured output
- Context variables (request_id, user_id, trace_id)
- Context managers for scoped logging
- Exception handling with stack traces
- Configurable formatters and handlers

### 4. Decorators (`decorators_example.py`)

Shows composable decorators for common patterns:

- `@cached` - Function result caching with TTL
- `@retry` - Retry logic with exponential backoff
- `@timed` - Performance monitoring
- `@validate` - Input validation
- Decorator composition patterns

**Key Features:**
- Async function support
- Decorator chaining with `DecoratorChain`
- Functional composition with `compose()`
- Configurable behaviors (TTL, retry attempts, etc.)
- Error handling and callbacks

## Running the Examples

Each example can be run independently:

```bash
# Event system example
python examples/shared_atoms/events_example.py

# Configuration example
python examples/shared_atoms/config_example.py

# Logging example
python examples/shared_atoms/logging_example.py

# Decorators example
python examples/shared_atoms/decorators_example.py
```

## Dependencies

Some examples require optional dependencies:

- **Pydantic** (for config validation): `pip install pydantic`
- **PyYAML** (for YAML config files): `pip install pyyaml`
- **tomli/toml** (for TOML config files): `pip install tomli`
- **structlog** (for advanced logging): `pip install structlog`

The examples will gracefully handle missing dependencies and show appropriate messages.

## Integration Patterns

### Event-Driven Architecture

```python
from pattern_stack.atoms.shared import EventBus, get_event_bus

# Subscribe to domain events
bus = get_event_bus()
bus.subscribe("user.registered", send_welcome_email)
bus.subscribe("order.placed", process_payment)

# Publish events from your business logic
await bus.publish(UserRegisteredEvent(user_id="123", email="user@example.com"))
```

### Configuration Management

```python
from pattern_stack.atoms.shared import load_config

# Load from multiple sources with validation
config = load_config(
    sources=["config/base.json", "config/production.json"],
    env_prefix="MYAPP",
    schema=AppConfigSchema
)
```

### Structured Logging

```python
from pattern_stack.atoms.shared import get_logger, LoggingContext

logger = get_logger(__name__)

async def handle_request(request_id: str):
    with LoggingContext(request_id=request_id):
        logger.info("Processing request", extra={"endpoint": "/api/users"})
```

### Decorator Patterns

```python
from pattern_stack.atoms.shared import cached, retry, timed, validate, DecoratorChain

# Individual decorators
@cached(ttl=300)
@retry(max_attempts=3)
@timed()
def expensive_api_call(param):
    # Implementation
    pass

# Decorator chaining
@DecoratorChain(my_function)\
    .validate(is_positive)\
    .cached(ttl=60)\
    .timed()\
    .build()
def chained_function(x):
    # Implementation
    pass
```

## Best Practices

1. **Events**: Use events for decoupling components and implementing cross-cutting concerns
2. **Configuration**: Layer your config sources (defaults → environment → runtime overrides)
3. **Logging**: Use structured logging with context for better observability
4. **Decorators**: Compose decorators to build reusable function behaviors

## Testing

All components include comprehensive test suites that demonstrate proper testing patterns for:

- Async functionality
- Error conditions
- Configuration scenarios
- Decorator composition
- Event handling
