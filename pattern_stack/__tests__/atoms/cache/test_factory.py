"""Factory selection tests for cache subsystem."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.cache.factory import get_cache, reset_cache


@pytest.mark.asyncio
async def test_factory_defaults_to_memory(monkeypatch: pytest.MonkeyPatch) -> None:
    # Ensure default settings
    reset_cache()
    cache = get_cache()
    # Memory backend exposes clear(namespace=None) without error
    await cache.clear()


@pytest.mark.asyncio
async def test_factory_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_cache()
    cache1 = get_cache()
    reset_cache()
    cache2 = get_cache()
    assert cache1 is not cache2
