"""Cache decorators built on the cache subsystem.

Provides a cached() decorator that supports both sync and async functions,
backed by the configured cache backend.
"""

from __future__ import annotations

import asyncio
import functools
import hashlib
from collections.abc import Callable
from typing import Any, TypeVar, cast

from pattern_stack.atoms.cache.factory import get_cache
from pattern_stack.atoms.config.settings import get_settings

F = TypeVar("F", bound=Callable[..., Any])


def _default_key_func(
    func: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]
) -> str:
    parts: list[str] = [func.__module__, func.__name__]
    for a in args:
        parts.append(repr(a))
    for k, v in sorted(kwargs.items()):
        parts.append(f"{k}={v!r}")
    return hashlib.md5("|".join(parts).encode()).hexdigest()


# Overload for better IDE support, but keeping implementation simple
# The actual type preservation happens via cast in the implementation


def cached(
    ttl: float | None = None,
    key_func: Callable[..., str] | None = None,
    *,
    namespace: str | None = None,
) -> Callable[[F], F]:
    """Cache function results using the subsystem backend.

    Args:
        ttl: Time to live in seconds. None => use settings.CACHE_TTL_DEFAULT.
        key_func: Custom key generator. If omitted, uses a stable MD5 over args/kwargs.
        namespace: Optional namespace; defaults to settings.CACHE_NAMESPACE_DEFAULT.
    """

    def decorator(func: F) -> F:
        settings = get_settings()
        default_ttl = int(
            ttl if ttl is not None else getattr(settings, "CACHE_TTL_DEFAULT", 300)
        )
        ns: str = (
            namespace
            if namespace is not None
            else str(getattr(settings, "CACHE_NAMESPACE_DEFAULT", "default"))
        )
        make_key = key_func

        if make_key is None:

            def make_key(*args: Any, **kwargs: Any) -> str:
                return _default_key_func(func, args, kwargs)

        cache = get_cache()

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            key = make_key(*args, **kwargs)

            async def _go() -> Any:
                existing = await cache.get(key, namespace=ns)
                if existing is not None:
                    return existing
                result = func(*args, **kwargs)
                await cache.set(key, result, ttl=default_ttl, namespace=ns)
                return result

            # Handle event loop for sync functions calling async cache
            try:
                # Standard approach: create new event loop for sync context
                return asyncio.run(_go())
            except RuntimeError as e:
                # Event loop issues (common in test environments)
                if "Event loop is closed" in str(
                    e
                ) or "There is no current event loop" in str(e):
                    # Try to create a fresh event loop
                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        try:
                            return loop.run_until_complete(_go())
                        finally:
                            loop.close()
                            asyncio.set_event_loop(None)
                    except Exception:
                        # Last resort: run without caching
                        import warnings

                        warnings.warn(
                            f"Cache disabled for {func.__name__}: Unable to create event loop. "
                            "Running without cache.",
                            RuntimeWarning,
                            stacklevel=2,
                        )
                        return func(*args, **kwargs)
                raise  # Re-raise other runtime errors

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            key = make_key(*args, **kwargs)
            existing = await cache.get(key, namespace=ns)
            if existing is not None:
                return existing
            result = await func(*args, **kwargs)
            await cache.set(key, result, ttl=default_ttl, namespace=ns)
            return result

        if asyncio.iscoroutinefunction(func):
            return cast("F", async_wrapper)
        return cast("F", sync_wrapper)

    return decorator
