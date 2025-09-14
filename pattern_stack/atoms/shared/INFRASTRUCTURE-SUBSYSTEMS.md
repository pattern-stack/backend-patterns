# Infrastructure Subsystems Pattern

## Overview

Infrastructure subsystems are specialized vertical slices within the atoms layer that provide swappable backend implementations for core infrastructure concerns. Unlike regular atoms which have single implementations, these subsystems support multiple backends (memory, Redis, distributed) selected via configuration.

## When to Use This Pattern

### Use Infrastructure Subsystems For:
- **Multiple Backend Requirements**: When you need memory for dev, Redis for production
- **Environment-Specific Behavior**: Different implementations for test/dev/prod
- **Future Extensibility**: When you know you'll need additional backends later
- **Cross-Cutting Concerns**: Infrastructure that touches many parts of the system

### Keep Simple Atoms For:
- **Single Implementation**: When there's only one way to do something
- **Pure Logic**: Validators, utilities, helpers with no external dependencies
- **Stable Components**: Things that won't need swapping or environment-specific behavior

## Current Subsystems

### 1. Cache Subsystem (`atoms/cache/`)
- **Purpose**: Provides caching with swappable backends
- **Implementation Status**: Implemented (Phase 0 + BE-76 enhancements)
- **Current Backends**: Memory (in-process), Redis (JSON-only)
- **Planned Backends**: Hybrid (L1+L2), DynamoDB
- **Used By**: UserEntity (enriched data), API responses, computed values
- **Public API**: `pattern_stack.atoms.cache` (CacheBase, get_cache, reset_cache, cache_get, cache_set, cache_delete, cache_clear) and `pattern_stack.atoms.cache.decorators.cached`
- **Features**:
  - Async context manager support for automatic resource cleanup
  - Optional metrics collection (hits, misses, evictions, etc.)
  - Type-safe decorators with proper overloads
- **Settings**:
  - `CACHE_BACKEND`: "memory" | "redis" (default: "memory")
  - `CACHE_TTL_DEFAULT`: int (default: 300 seconds)
    - Used when TTL is not specified or is None
    - TTL=0 or negative values will use this default
    - Minimum effective TTL is 1 second
  - `CACHE_NAMESPACE_DEFAULT`: str (default: "default")
  - `CACHE_MAX_SIZE`: int (default: 10000, memory backend only)
  - `CACHE_ALLOW_GLOBAL_CLEAR`: bool (default: false) - Enable cache.clear() without namespace
  - `CACHE_METRICS_ENABLED`: bool (default: false) - Enable metrics collection
  - Reuses `REDIS_URL`, `REDIS_ENABLED`, `REDIS_TIMEOUT`, `REDIS_MAX_CONNECTIONS` for Redis backend.

#### Usage Examples

Direct API with Context Manager
```python
from pattern_stack.atoms.cache import get_cache

async def demo_direct() -> None:
    # Use as context manager for automatic cleanup
    async with get_cache() as cache:
        await cache.set("user:42", {"name": "Ava"}, ttl=300, namespace="users")
        data = await cache.get("user:42", namespace="users")
        print(data)
```

Decorator (async and sync)
```python
from pattern_stack.atoms.cache.decorators import cached

@cached(ttl=60, namespace="calc")
async def expensive_async(x: int) -> int:
    return x * 2

@cached(ttl=60, namespace="calc")
def expensive_sync(y: int) -> int:
    return y + 3
```

Metrics Collection
```python
# Enable metrics via settings: CACHE_METRICS_ENABLED=true
cache = get_cache()
# ... perform operations ...
metrics = cache.get_metrics()
if metrics:
    print(f"Hit rate: {metrics['hit_rate']:.2%}")
    print(f"Miss rate: {metrics['miss_rate']:.2%}")
```

See example: `examples/cache_subsystem_demo.py`.

### 2. Rate Limiting Subsystem (`atoms/rate_limit/`) - Planned
- **Purpose**: Request rate limiting with distributed support
- **Current State**: Embedded in `security/rate_limit.py`
- **Planned Backends**: Memory, Redis, Distributed coordinator
- **Used By**: API endpoints, authentication, resource protection

### 3. Event Bus Subsystem (`atoms/events/`) - Future
- **Purpose**: Event-driven communication between components
- **Current State**: Simple in-process bus in `shared/events.py`
- **Planned Backends**: Memory, Redis PubSub, Kafka, AWS EventBridge
- **Used By**: Audit logging, notifications, workflows

### 4. Context Subsystem (`atoms/context/`) - Future
- **Purpose**: Request context and distributed tracing
- **Planned Backends**: ThreadLocal, AsyncContext, OpenTelemetry
- **Used By**: Logging, audit, tracing, multi-tenancy

## Architecture Pattern

### Directory Structure
```
atoms/{subsystem}/
├── __init__.py          # Public API exports
├── base.py              # Abstract base class or Protocol
├── backends/            # Implementation variants
│   ├── __init__.py
│   ├── memory.py        # In-memory implementation
│   ├── redis.py         # Redis implementation
│   └── distributed.py   # Distributed implementation
├── factory.py           # Dependency injection/factory
├── config.py            # Subsystem-specific configuration
├── decorators.py        # Optional: Convenience decorators
└── types.py            # Optional: Type definitions
```

### Base Class Pattern

```python
# atoms/cache/base.py
from abc import ABC, abstractmethod
from typing import Any, Optional

class CacheBase(ABC):
    """Abstract base class for cache implementations."""

    @abstractmethod
    async def get(self, key: str, namespace: str = "default") -> Optional[Any]:
        """Retrieve value from cache."""
        pass

    @abstractmethod
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        namespace: str = "default"
    ) -> None:
        """Store value in cache."""
        pass

    @abstractmethod
    async def delete(self, key: str, namespace: str = "default") -> bool:
        """Remove value from cache."""
        pass

    @abstractmethod
    async def clear(self, namespace: Optional[str] = None) -> None:
        """Clear cache namespace or entire cache."""
        pass
```

### Factory Pattern

```python
# atoms/cache/factory.py
from typing import Optional
from pattern_stack.atoms.config import settings
from .base import CacheBase
from .backends.memory import MemoryCache

_cache_instance: Optional[CacheBase] = None

def get_cache() -> CacheBase:
    """Get configured cache instance (singleton)."""
    global _cache_instance

    if _cache_instance is None:
        # Configuration-driven selection
        backend = settings.CACHE_BACKEND  # "memory", "redis", etc.

        if backend == "redis" and settings.REDIS_URL:
            from .backends.redis import RedisCache
            _cache_instance = RedisCache(settings.REDIS_URL)
        else:
            # Default to memory
            _cache_instance = MemoryCache()

    return _cache_instance

def reset_cache() -> None:
    """Reset cache instance (mainly for testing)."""
    global _cache_instance
    if _cache_instance:
        _cache_instance.clear()
    _cache_instance = None
```

### Public API

```python
# atoms/cache/__init__.py
"""Cache subsystem - provides caching with swappable backends."""

from .base import CacheBase
from .factory import get_cache, reset_cache

# Optional: Convenience shortcuts
async def cache_get(key: str, namespace: str = "default"):
    """Convenience function for cache get."""
    cache = get_cache()
    return await cache.get(key, namespace)

async def cache_set(key: str, value: Any, ttl: Optional[int] = None, namespace: str = "default"):
    """Convenience function for cache set."""
    cache = get_cache()
    return await cache.set(key, value, ttl, namespace)

__all__ = [
    "CacheBase",
    "get_cache",
    "reset_cache",
    "cache_get",
    "cache_set",
]
```

## Implementation Guidelines

### 1. Start Simple
- Begin with abstract base class (ABC) rather than Protocols
- Implement memory backend first
- Add configuration only as needed
- Keep decorators and extras for later phases

### 2. Maintain Backward Compatibility
- When refactoring existing code into subsystem:
  - Keep same method signatures
  - Preserve existing behavior
  - Update imports carefully
  - Ensure all tests pass

### 3. Testing Strategy
```python
# __tests__/atoms/cache/test_base.py
class TestCacheContract:
    """Test that all backends meet the contract."""

    @pytest.fixture
    def cache_backend(self, request):
        """Parametrized fixture for testing all backends."""
        backend_type = request.param
        if backend_type == "memory":
            return MemoryCache()
        # Add other backends as implemented

    @pytest.mark.parametrize("cache_backend", ["memory"], indirect=True)
    async def test_get_set(self, cache_backend):
        """Test basic get/set operations."""
        await cache_backend.set("key", "value")
        assert await cache_backend.get("key") == "value"
```

### 4. Configuration Approach
- Use environment variables for backend selection
- Provide sensible defaults (memory for dev/test)
- Allow override via settings
- Document configuration options clearly

## Migration Path

### Phase 0: Abstraction (Current)
- Create subsystem structure
- Move existing implementation to backend
- Add base class/factory
- Update imports
- Zero functional changes

### Phase 1: Redis Backend
- Implement Redis backend
- Add connection pooling
- Handle failures gracefully
- Add integration tests

### Phase 2: Advanced Features
- Decorators for convenience
- Metrics and monitoring
- Cache warming/preloading
- Distributed coordination

### Phase 3: Ecosystem Integration
- Plugin system for custom backends
- Integration with observability stack
- Performance optimizations
- Multi-tier caching

## Decision Framework

### Should This Be a Subsystem?

Ask these questions:
1. **Will it need multiple implementations?** → Yes = Subsystem
2. **Is it environment-specific?** → Yes = Subsystem
3. **Is it a cross-cutting concern?** → Yes = Consider subsystem
4. **Is it pure logic/utilities?** → No = Keep as simple atom
5. **Will it need to scale differently?** → Yes = Subsystem

### Examples:

✅ **Good Subsystem Candidates**:
- Cache (memory → Redis → distributed)
- Rate limiting (memory → Redis → coordinated)
- Events (in-process → pub/sub → streaming)
- Metrics (console → Prometheus → DataDog)

❌ **Keep as Simple Atoms**:
- Validators (pure logic)
- Password hashing (single implementation)
- JWT utilities (standard implementation)
- Data mixins (SQLAlchemy-specific)

## Best Practices

1. **Keep interfaces minimal** - Only require methods that all backends can implement
2. **Handle failures gracefully** - Backends should degrade gracefully
3. **Make it testable** - Abstract dependencies, provide test doubles
4. **Document backend differences** - Be clear about guarantees each backend provides
5. **Version carefully** - Subsystem changes affect many components

## Future Considerations

As Pattern Stack grows, infrastructure subsystems will:
- Support plugin architecture for custom backends
- Provide standardized metrics and monitoring
- Enable A/B testing of infrastructure choices
- Support gradual migration between backends
- Integrate with cloud-native services

This pattern ensures Pattern Stack can scale from single-instance development to distributed production without architectural changes.
