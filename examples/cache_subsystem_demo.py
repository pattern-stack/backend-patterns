"""Cache subsystem demo: shows direct API and decorator usage.

Run with:
  uv run python examples/cache_subsystem_demo.py
or
  python examples/cache_subsystem_demo.py

Note: Uses the memory backend by default.

Features demonstrated:
1. Decorator usage for caching functions
2. Direct cache API usage
3. Async context manager support
4. Metrics collection and reporting
"""

from __future__ import annotations

import asyncio

import pattern_stack.atoms.cache.factory as cache_factory

# Note: To enable metrics, you would typically set this in your environment
# before starting the application. For this demo, we'll create a cache
# with metrics enabled directly.
from pattern_stack.atoms.cache import get_cache, reset_cache
from pattern_stack.atoms.cache.backends.memory import MemoryCache
from pattern_stack.atoms.cache.decorators import cached


@cached(ttl=2, namespace="demo")
async def expensive_async(x: int) -> int:
    print("Computing expensive_async...")
    await asyncio.sleep(0.01)
    return x * 2


# Note: sync decorators with async cache backend have limitations
# when called from async context. Consider using async functions instead.
@cached(ttl=2, namespace="demo")
async def expensive_sync_as_async(y: int) -> int:
    print("Computing expensive_sync_as_async...")
    return y + 3


async def demo_direct_api() -> None:
    cache = get_cache()
    await cache.set("user:42", {"name": "Ava"}, ttl=5, namespace="users")
    data = await cache.get("user:42", namespace="users")
    print("Direct API fetched:", data)


async def demo_decorators() -> None:
    # First call computes
    r1 = await expensive_async(5)
    print("expensive_async(5) =>", r1)
    # Second call hits cache
    r2 = await expensive_async(5)
    print("expensive_async(5) (cached) =>", r2)

    # Async version of sync function
    s1 = await expensive_sync_as_async(10)
    print("expensive_sync_as_async(10) =>", s1)
    s2 = await expensive_sync_as_async(10)
    print("expensive_sync_as_async(10) (cached) =>", s2)


async def demo_context_manager() -> None:
    """Demonstrate async context manager support."""
    print("\n=== Context Manager Demo ===")

    # Use cache with context manager for automatic cleanup
    async with get_cache() as cache:
        await cache.set("temp_key", "temp_value", ttl=10)
        value = await cache.get("temp_key")
        print(f"Value in context: {value}")

    # Cache is still usable after context
    cache = get_cache()
    value = await cache.get("temp_key")
    print(f"Value after context: {value}")


async def demo_metrics() -> None:
    """Demonstrate metrics collection."""
    print("\n=== Metrics Demo ===")

    cache = get_cache()

    # Perform some operations
    await cache.set("metric_test", "value1")
    await cache.get("metric_test")  # Hit
    await cache.get("missing_key")  # Miss
    await cache.get("metric_test")  # Hit
    await cache.delete("metric_test")

    # Get metrics
    metrics = cache.get_metrics()
    if metrics:
        print("Cache Metrics:")
        print(f"  Hits: {metrics['hits']}")
        print(f"  Misses: {metrics['misses']}")
        print(f"  Sets: {metrics['sets']}")
        print(f"  Deletes: {metrics['deletes']}")
        print(f"  Hit Rate: {metrics['hit_rate']:.2%}")
        print(f"  Miss Rate: {metrics['miss_rate']:.2%}")
    else:
        print("Metrics not enabled")


async def main() -> None:
    # Reset cache and set up with metrics enabled for demo
    reset_cache()

    # For metrics demo, manually set up cache with metrics enabled
    cache_factory._cache_instance = MemoryCache(
        max_size=10000, default_ttl=300, enable_metrics=True
    )

    print("=== Direct API Demo ===")
    await demo_direct_api()

    print("\n=== Decorator Demo ===")
    await demo_decorators()

    await demo_context_manager()
    await demo_metrics()


if __name__ == "__main__":
    asyncio.run(main())
