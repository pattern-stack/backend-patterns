"""Tests for TTLCache and CacheManager."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from freezegun import freeze_time

import pattern_stack.atoms.shared.cache as cache_module
from pattern_stack.atoms.shared.cache import CacheManager, TTLCache


@pytest.fixture
def fresh_cache_manager(monkeypatch: pytest.MonkeyPatch) -> CacheManager:
    manager = CacheManager()
    monkeypatch.setattr(cache_module, "cache_manager", manager)
    return manager


def test_ttlcache_get_set_and_expiry() -> None:
    """Items should expire after the configured TTL."""
    cache = TTLCache(default_ttl=timedelta(seconds=30))
    base = datetime.now(UTC)

    with freeze_time(base):
        cache.set("key", "value")
        assert cache.get("key") == "value"

    with freeze_time(base + timedelta(seconds=31)):
        assert cache.get("key") is None


def test_ttlcache_lru_eviction() -> None:
    """Cache should evict least-recently-used entry when exceeding max size."""
    cache = TTLCache(max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.size() == 2

    # Touch "a" so "b" becomes the least recently used entry
    assert cache.get("a") == 1

    cache.set("c", 3)
    assert cache.size() == 2
    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3


def test_ttlcache_cleanup_expired() -> None:
    """cleanup_expired should remove expired items and report count."""
    cache = TTLCache()
    base = datetime.now(UTC)

    with freeze_time(base):
        cache.set("short", "value", ttl=timedelta(seconds=1))
        cache.set("long", "value", ttl=timedelta(seconds=10))

    with freeze_time(base + timedelta(seconds=2)):
        removed = cache.cleanup_expired()
        assert removed == 1
        assert cache.size() == 1
        assert cache.get("long") == "value"


def test_cache_manager_reuses_named_cache(fresh_cache_manager: CacheManager) -> None:
    """get_cache should reuse existing caches rather than recreate them."""
    manager = fresh_cache_manager
    cache1 = manager.get_cache("default", max_size=2)
    cache2 = manager.get_cache("default", max_size=100)

    assert cache1 is cache2
    assert cache1.max_size == 2  # original configuration preserved


def test_cache_manager_clear_and_cleanup(fresh_cache_manager: CacheManager) -> None:
    """clear_cache, clear_all, and cleanup_all should operate on stored caches."""
    manager = fresh_cache_manager
    cache_a = manager.get_cache("a")
    cache_b = manager.get_cache("b")

    cache_a.set("key", "value")
    cache_b.set("key", "value")
    assert cache_a.size() == 1
    assert cache_b.size() == 1

    manager.clear_cache("a")
    assert cache_a.size() == 0
    assert cache_b.size() == 1

    results = manager.cleanup_all()
    assert results == {"a": 0, "b": 0}

    manager.clear_all()
    assert cache_b.size() == 0


def test_global_cache_manager_reference_updated(
    fresh_cache_manager: CacheManager,
) -> None:
    """Patching cache_manager should provide the same instance via module attribute."""
    assert cache_module.cache_manager is fresh_cache_manager
    cache = cache_module.cache_manager.get_cache("global")
    cache.set("value", 123)
    assert cache_module.cache_manager.get_cache("global").get("value") == 123
