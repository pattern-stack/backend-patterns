"""Cache subsystem demo: shows direct API and decorator usage.

Run with:
  uv run python examples/cache_subsystem_demo.py
or
  python examples/cache_subsystem_demo.py

Note: Uses the memory backend by default.
"""

from __future__ import annotations

import asyncio

from pattern_stack.atoms.cache import get_cache
from pattern_stack.atoms.cache.decorators import cached


@cached(ttl=2, namespace="demo")
async def expensive_async(x: int) -> int:
    print("Computing expensive_async...")
    await asyncio.sleep(0.01)
    return x * 2


@cached(ttl=2, namespace="demo")
def expensive_sync(y: int) -> int:
    print("Computing expensive_sync...")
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

    # Sync function via decorator
    s1 = expensive_sync(10)
    print("expensive_sync(10) =>", s1)
    s2 = expensive_sync(10)
    print("expensive_sync(10) (cached) =>", s2)


async def main() -> None:
    await demo_direct_api()
    await demo_decorators()


if __name__ == "__main__":
    asyncio.run(main())
