# Pattern Stack Package Plan (v3)

## Overview

This document outlines the plan to transform the current FantasyHoops application into a reusable Pattern Stack framework package. The package will provide the Atomic Architecture framework, a complete authentication system, and comprehensive testing utilities.

## Package Structure

Based on review of the existing codebase, here's the updated structure with decorators and logging in the shared module:

```
pattern-stack/
├── pattern_stack/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── loader.py        # AtomicLoader for plugin discovery
│   │   ├── registry.py      # Domain registry
│   │   └── validator.py     # Architecture validation
│   ├── atoms/
│   │   ├── __init__.py
│   │   ├── shared/          # Core dependencies
│   │   │   ├── __init__.py
│   │   │   ├── events.py    # Event system (already exists)
│   │   │   ├── config_loader.py  # Configuration file loading utilities
│   │   │   ├── logging.py   # Centralized logging configuration (NEW)
│   │   │   └── decorators.py # Common decorators (NEW)
│   │   ├── config/          # Configuration management
│   │   │   ├── __init__.py
│   │   │   └── settings.py  # Main settings with environment support
│   │   ├── data/            # Database layer
│   │   │   ├── __init__.py
│   │   │   ├── base.py      # SQLAlchemy Base and metadata
│   │   │   ├── database.py  # Engine management and connection pooling
│   │   │   ├── session.py   # Session management and get_db dependency
│   │   │   └── mixins.py    # Reusable model mixins (TimestampMixin, etc.)
│   │   ├── exceptions/      # Application-wide exceptions
│   │   │   └── __init__.py  # BaseAppError, NotFoundError, ValidationError, etc.
│   │   ├── models/          # Shared domain types
│   │   │   ├── __init__.py
│   │   │   ├── enums.py     # Generic enums (remove NBA-specific)
│   │   │   └── types.py     # Base type definitions (remove NBA types)
│   │   ├── security/        # Security utilities (NEW - extract from existing)
│   │   │   ├── __init__.py
│   │   │   ├── hashing.py   # Password hashing utilities
│   │   │   ├── tokens.py    # JWT token generation/validation
│   │   │   └── permissions.py # Permission decorators and utilities (NEW)
│   │   ├── validators/      # Reusable validators
│   │   │   ├── __init__.py
│   │   │   ├── common.py    # Common field validators
│   │   │   └── pagination.py # Pagination validators
│   │   └── api/             # API utilities
│   │       ├── __init__.py
│   │       ├── pagination.py
│   │       ├── responses.py
│   │       ├── exception_handlers.py  # FastAPI exception handling
│   │       └── versioning.py
│   ├── features/
│   │   ├── __init__.py
│   │   ├── users/           # User data management
│   │   │   ├── __init__.py
│   │   │   ├── models.py    # User model
│   │   │   ├── schemas.py   # User schemas (or schemas/ subdirectory)
│   │   │   └── service.py   # User CRUD operations
│   │   └── auth/            # Authentication infrastructure (NEW)
│   │       ├── __init__.py
│   │       ├── models.py    # RefreshToken model (if storing tokens)
│   │       ├── schemas.py   # Token, TokenResponse, LoginRequest schemas
│   │       └── service.py   # JWT operations, token management
│   ├── molecules/
│   │   ├── __init__.py
│   │   ├── entities/        # Domain entities
│   │   │   ├── __init__.py
│   │   │   └── user.py      # User domain entity
│   │   ├── workflows/       # Business workflows
│   │   │   ├── __init__.py
│   │   │   └── auth_workflow.py  # Login/register/logout orchestration
│   │   └── apis/            # API facades with permissions
│   │       ├── __init__.py
│   │       ├── user_api.py  # User operations with permissions
│   │       └── auth_api.py  # Auth operations with permissions
│   ├── organisms/
│   │   ├── __init__.py
│   │   └── api/
│   │       ├── __init__.py
│   │       ├── deps.py      # Dependency injection (get_db, get_current_user, RequireRole)
│   │       └── v1/
│   │           ├── __init__.py
│   │           ├── router.py
│   │           ├── auth.py   # Auth endpoints
│   │           └── users.py  # User endpoints
│   ├── testing/             # Test framework
│   │   ├── __init__.py
│   │   ├── base.py          # BaseServiceTest, BaseAPITest
│   │   ├── benchmarks.py    # Performance benchmark decorator and utilities
│   │   ├── fixtures.py      # Common test fixtures
│   │   ├── factories.py     # Generic test factories
│   │   └── utils.py         # Test utilities (including AtomicArchitectureValidator)
│   └── cli/                 # CLI tools
│       ├── __init__.py
│       ├── main.py          # CLI entry point
│       ├── init.py          # Project initialization
│       ├── validate.py      # Architecture validation
│       └── migrate.py       # Migration helpers
├── pyproject.toml
├── README.md
└── LICENSE
```

## Logging and Events Integration

### 1. Centralized Logging with Event Integration

```python
# pattern_stack/atoms/shared/logging.py
import logging
import logging.config
import asyncio
from typing import Optional, Dict, Any
from pattern_stack.atoms.shared.events import get_event_bus, EventBus

class EventEmittingHandler(logging.Handler):
    """Logging handler that emits events for critical logs."""
    
    def __init__(self, event_bus: Optional[EventBus] = None):
        super().__init__()
        self.event_bus = event_bus
    
    def emit(self, record: logging.LogRecord) -> None:
        """Emit log record and optionally publish as event."""
        # Always do standard logging
        msg = self.format(record)
        print(msg)  # Or write to file, etc.
        
        # Emit events for ERROR and CRITICAL logs
        if self.event_bus and record.levelno >= logging.ERROR:
            try:
                # Create async task for event publishing
                asyncio.create_task(self.event_bus.publish("log.error", {
                    "level": record.levelname,
                    "message": record.getMessage(),
                    "module": record.module,
                    "pathname": record.pathname,
                    "lineno": record.lineno,
                    "exc_info": str(record.exc_info) if record.exc_info else None,
                    "timestamp": record.created
                }))
            except RuntimeError:
                # Not in async context, skip event emission
                pass

def setup_logging(
    level: str = "INFO",
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    log_file: Optional[str] = None,
    emit_error_events: bool = True
) -> None:
    """Configure logging for Pattern Stack applications.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        format: Log message format
        log_file: Optional file path for log output
        emit_error_events: Whether to emit events for ERROR/CRITICAL logs
    """
    config: Dict[str, Any] = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": format
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "default",
                "stream": "ext://sys.stdout"
            }
        },
        "loggers": {
            "pattern_stack": {
                "level": level,
                "handlers": ["console"],
                "propagate": False
            }
        },
        "root": {
            "level": level,
            "handlers": ["console"]
        }
    }
    
    if log_file:
        config["handlers"]["file"] = {
            "class": "logging.FileHandler",
            "formatter": "default",
            "filename": log_file
        }
        config["loggers"]["pattern_stack"]["handlers"].append("file")
    
    # Apply basic config first
    logging.config.dictConfig(config)
    
    # Add event emitting handler if requested
    if emit_error_events:
        try:
            event_bus = get_event_bus()
            handler = EventEmittingHandler(event_bus)
            handler.setFormatter(logging.Formatter(format))
            logging.getLogger("pattern_stack").addHandler(handler)
        except RuntimeError:
            # Event bus not initialized, skip event integration
            pass

def get_logger(name: str) -> logging.Logger:
    """Get a logger instance for Pattern Stack modules.
    
    Args:
        name: Module name (will be prefixed with 'pattern_stack.')
        
    Returns:
        Logger instance
    """
    # If already prefixed, use as-is
    if name.startswith("pattern_stack."):
        return logging.getLogger(name)
    
    # Otherwise, add prefix
    return logging.getLogger(f"pattern_stack.{name}")

# Event types for logging events
class LogEventTypes:
    """Standard log-related event types."""
    LOG_ERROR = "log.error"
    LOG_CRITICAL = "log.critical"
    LOG_WARNING = "log.warning"
```

### 2. Common Decorators

```python
# pattern_stack/atoms/shared/decorators.py
from functools import wraps, lru_cache
from typing import TypeVar, Callable, Any, Optional
import asyncio
import time
from pattern_stack.atoms.shared.logging import get_logger
from pattern_stack.atoms.shared.events import get_event_bus

logger = get_logger("decorators")

F = TypeVar('F', bound=Callable[..., Any])

def timer(
    log_level: str = "DEBUG",
    event_type: Optional[str] = None
) -> Callable[[F], F]:
    """Decorator to time function execution.
    
    Args:
        log_level: Level to log timing at (DEBUG, INFO, etc.)
        event_type: Optional event type to publish timing to
    """
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            result = func(*args, **kwargs)
            duration = time.time() - start
            
            msg = f"{func.__name__} took {duration:.3f}s"
            getattr(logger, log_level.lower())(msg)
            
            if event_type:
                try:
                    bus = get_event_bus()
                    asyncio.create_task(bus.publish(event_type, {
                        "function": func.__name__,
                        "duration": duration
                    }))
                except:
                    pass
            
            return result
        return wrapper
    return decorator

def async_timer(
    log_level: str = "DEBUG",
    event_type: Optional[str] = None
) -> Callable[[F], F]:
    """Decorator to time async function execution."""
    def decorator(func: F) -> F:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start = time.time()
            result = await func(*args, **kwargs)
            duration = time.time() - start
            
            msg = f"{func.__name__} took {duration:.3f}s"
            getattr(logger, log_level.lower())(msg)
            
            if event_type:
                try:
                    bus = get_event_bus()
                    await bus.publish(event_type, {
                        "function": func.__name__,
                        "duration": duration
                    })
                except:
                    pass
            
            return result
        return wrapper
    return decorator

def retry(
    attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """Decorator to retry failed operations with exponential backoff.
    
    Args:
        attempts: Maximum number of attempts
        delay: Initial delay between attempts in seconds
        backoff: Multiplier for delay on each attempt
        exceptions: Tuple of exceptions to catch and retry
    """
    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            for attempt in range(attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    if attempt == attempts - 1:
                        logger.error(f"{func.__name__} failed after {attempts} attempts: {e}")
                        raise
                    wait_time = delay * (backoff ** attempt)
                    logger.warning(
                        f"{func.__name__} failed (attempt {attempt + 1}/{attempts}), "
                        f"retrying in {wait_time}s: {e}"
                    )
                    await asyncio.sleep(wait_time)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            for attempt in range(attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == attempts - 1:
                        logger.error(f"{func.__name__} failed after {attempts} attempts: {e}")
                        raise
                    wait_time = delay * (backoff ** attempt)
                    logger.warning(
                        f"{func.__name__} failed (attempt {attempt + 1}/{attempts}), "
                        f"retrying in {wait_time}s: {e}"
                    )
                    time.sleep(wait_time)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator

def deprecated(
    message: str,
    version: Optional[str] = None
) -> Callable[[F], F]:
    """Mark a function as deprecated.
    
    Args:
        message: Deprecation message
        version: Version when deprecated
    """
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args, **kwargs):
            warning = f"{func.__name__} is deprecated"
            if version:
                warning += f" (since v{version})"
            warning += f": {message}"
            logger.warning(warning)
            return func(*args, **kwargs)
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            warning = f"{func.__name__} is deprecated"
            if version:
                warning += f" (since v{version})"
            warning += f": {message}"
            logger.warning(warning)
            return await func(*args, **kwargs)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return wrapper
    return decorator

# Re-export common decorators
__all__ = [
    "timer",
    "async_timer",
    "retry",
    "deprecated",
    "lru_cache"  # Re-exported from functools
]
```

### 3. Event Types Update

```python
# In pattern_stack/atoms/shared/events.py (append to existing EventTypes)
class EventTypes:
    """Standard event type constants."""
    
    # ... existing event types ...
    
    # Logging events
    LOG_ERROR = "log.error"
    LOG_CRITICAL = "log.critical"
    LOG_WARNING = "log.warning"
    
    # Performance events
    SLOW_OPERATION = "performance.slow_operation"
    MEMORY_HIGH = "performance.memory_high"
    
    # System events
    STARTUP = "system.startup"
    SHUTDOWN = "system.shutdown"
    HEALTH_CHECK_FAILED = "system.health_check_failed"
```

## Key Benefits of This Approach

### 1. Unified Logging and Events

- Errors automatically emit events for monitoring/alerting
- Performance metrics can be both logged and evented
- Components can subscribe to log events for custom handling

### 2. Decorators in Shared

- Consistent location with other shared utilities
- Access to both logging and events
- Natural place for cross-cutting concerns

### 3. Flexible Integration

```python
# Example usage in a service
from pattern_stack.atoms.shared.logging import get_logger
from pattern_stack.atoms.shared.decorators import async_timer, retry
from pattern_stack.atoms.shared.events import get_event_bus

logger = get_logger(__name__)

class UserService:
    @async_timer(event_type="user.operation.timed")
    @retry(attempts=3, exceptions=(DatabaseError,))
    async def create_user(self, db: AsyncSession, user_data: UserCreate) -> User:
        logger.info(f"Creating user: {user_data.email}")
        # ... implementation ...
```

### 4. Event Handlers for Monitoring

```python
# Example monitoring setup
async def handle_error_logs(event: Event) -> None:
    """Send critical errors to monitoring service."""
    if event.data["level"] == "CRITICAL":
        await monitoring.send_alert(event.data)

async def handle_slow_operations(event: Event) -> None:
    """Track slow operations for performance analysis."""
    if event.data["duration"] > 1.0:
        await metrics.record_slow_op(event.data)

# Subscribe to events
bus = get_event_bus()
bus.subscribe("log.error", handle_error_logs)
bus.subscribe("user.operation.timed", handle_slow_operations)
```

This integrated approach gives users powerful tools for observability and debugging while maintaining clean separation of concerns!

## Performance Benchmark System

### Performance Testing Framework

Pattern Stack includes a built-in performance benchmark system to prevent performance regressions:

```python
# pattern_stack/testing/benchmarks.py
import time
import functools
from typing import Callable, TypeVar, Dict, Any, Optional, Literal
import pytest
import statistics

class PerformanceMetric:
    """Container for performance metrics."""
    
    def __init__(
        self,
        name: str,
        value: float,
        unit: str = "seconds",
        direction: Literal["lower_is_better", "higher_is_better"] = "lower_is_better"
    ):
        self.name = name
        self.value = value
        self.unit = unit
        self.direction = direction
    
    def is_regression(self, baseline: float, threshold: float = 0.1) -> bool:
        """Check if this metric represents a regression from baseline."""
        if self.direction == "lower_is_better":
            return self.value > baseline * (1 + threshold)
        else:
            return self.value < baseline * (1 - threshold)

def performance_benchmark(
    name: Optional[str] = None,
    iterations: int = 100,
    warmup_iterations: int = 10,
    metric: Literal["time", "custom"] = "time",
    direction: Literal["lower_is_better", "higher_is_better"] = "lower_is_better"
):
    """Decorator to mark and measure performance benchmarks."""
    # Implementation details...
```

### Usage Examples

```python
# In your tests
from pattern_stack.testing.benchmarks import performance_benchmark

class TestAuthPerformance:
    @performance_benchmark(
        name="password_hashing",
        iterations=50,
        warmup_iterations=5
    )
    def test_password_hashing_performance(self):
        """Ensure bcrypt performance doesn't regress."""
        hash_password("test_password_123!")
    
    @performance_benchmark(
        metric="custom",
        direction="higher_is_better"
    )
    def test_compression_ratio(self):
        """Test compression efficiency."""
        original_size = 1000
        compressed_size = compress_data(data)
        return {"metric": original_size / compressed_size, "unit": "ratio"}
```

### CI/CD Integration

The package includes GitHub Actions workflow for:
- Running all tests with 80% coverage requirement
- Code quality checks (ruff, mypy, atomic-lint)
- Performance regression detection
- Automatic benchmark comparison between branches

### Local Development

Developers can run performance checks locally:
```bash
# Run all benchmarks
pytest -m performance_benchmark

# Compare with main branch
make performance-regression
```

This ensures critical operations like password hashing, token generation, and database queries maintain consistent performance across releases.