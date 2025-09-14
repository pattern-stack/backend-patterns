"""Tests for subsystem-backed cache decorator."""

from __future__ import annotations

import asyncio

import pytest

from pattern_stack.atoms.cache.decorators import cached
from pattern_stack.atoms.cache.factory import reset_cache


@pytest.fixture(autouse=True)
def reset_cache_before_test():
    """Reset cache singleton before each test for isolation."""
    reset_cache()
    yield
    reset_cache()


@pytest.mark.asyncio
async def test_async_decorator_caches_results() -> None:
    call_count = 0

    @cached(ttl=60, namespace="test_async")
    async def expensive_async(x: int) -> int:
        nonlocal call_count
        call_count += 1
        await asyncio.sleep(0)
        return x * 2

    r1 = await expensive_async(5)
    r2 = await expensive_async(5)

    assert r1 == 10
    assert r2 == 10
    assert call_count == 1


def test_sync_decorator_caches_results() -> None:
    call_count = 0

    @cached(ttl=60, namespace="test_sync")
    def expensive_sync(x: int) -> int:
        nonlocal call_count
        call_count += 1
        return x + 3

    r1 = expensive_sync(5)
    r2 = expensive_sync(5)

    assert r1 == 8
    assert r2 == 8
    assert call_count == 1
