"""Specific tests for FileCache behavior (disk persistence, TTL, namespaces)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from freezegun import freeze_time

from pattern_stack.atoms.cache.backends.file import FileCache


@pytest.fixture
def cache(tmp_path: Path) -> FileCache:
    """Provide a FileCache backed by a temporary directory."""
    return FileCache(base_dir=tmp_path, default_ttl=300)


@pytest.mark.asyncio
async def test_set_and_get(cache: FileCache) -> None:
    """Basic round-trip: set a value and retrieve it."""
    await cache.set("greeting", "hello", ttl=60)
    result = await cache.get("greeting")
    assert result == "hello"


@pytest.mark.asyncio
async def test_set_and_get_complex_value(cache: FileCache) -> None:
    """Round-trip with a complex JSON-serializable value."""
    value = {"items": [1, 2, 3], "nested": {"flag": True}}
    await cache.set("complex", value, ttl=60)
    result = await cache.get("complex")
    assert result == value


@pytest.mark.asyncio
async def test_get_missing_key(cache: FileCache) -> None:
    """Getting a non-existent key returns None."""
    result = await cache.get("nonexistent")
    assert result is None


@pytest.mark.asyncio
async def test_ttl_expiration(cache: FileCache) -> None:
    """Expired keys return None and are cleaned up."""
    base = datetime.now(UTC)

    with freeze_time(base):
        await cache.set("ephemeral", "value", ttl=1)
        assert await cache.get("ephemeral") == "value"

    with freeze_time(base + timedelta(seconds=2)):
        assert await cache.get("ephemeral") is None


@pytest.mark.asyncio
async def test_default_ttl(tmp_path: Path) -> None:
    """Values use the constructor default_ttl when no explicit TTL is given."""
    base = datetime.now(UTC)
    cache = FileCache(base_dir=tmp_path, default_ttl=5)

    with freeze_time(base):
        await cache.set("key", "val")
        assert await cache.get("key") == "val"

    # Still alive at 4 seconds
    with freeze_time(base + timedelta(seconds=4)):
        assert await cache.get("key") == "val"

    # Expired at 6 seconds
    with freeze_time(base + timedelta(seconds=6)):
        assert await cache.get("key") is None


@pytest.mark.asyncio
async def test_delete(cache: FileCache) -> None:
    """Delete returns True when key existed, False otherwise."""
    await cache.set("to_delete", "val", ttl=60)

    assert await cache.delete("to_delete") is True
    assert await cache.get("to_delete") is None

    # Deleting again returns False
    assert await cache.delete("to_delete") is False


@pytest.mark.asyncio
async def test_delete_missing_key(cache: FileCache) -> None:
    """Deleting a key that never existed returns False."""
    assert await cache.delete("never_existed") is False


@pytest.mark.asyncio
async def test_clear_namespace(cache: FileCache) -> None:
    """Clearing a namespace removes only keys in that namespace."""
    await cache.set("k1", "v1", ttl=60, namespace="ns1")
    await cache.set("k2", "v2", ttl=60, namespace="ns2")

    await cache.clear(namespace="ns1")

    assert await cache.get("k1", namespace="ns1") is None
    assert await cache.get("k2", namespace="ns2") == "v2"


@pytest.mark.asyncio
async def test_clear_all(cache: FileCache) -> None:
    """Clearing without namespace removes everything."""
    await cache.set("k1", "v1", ttl=60, namespace="ns1")
    await cache.set("k2", "v2", ttl=60, namespace="ns2")

    await cache.clear()

    assert await cache.get("k1", namespace="ns1") is None
    assert await cache.get("k2", namespace="ns2") is None


@pytest.mark.asyncio
async def test_clear_nonexistent_namespace(cache: FileCache) -> None:
    """Clearing a namespace that does not exist is a no-op."""
    await cache.clear(namespace="does_not_exist")  # Should not raise


@pytest.mark.asyncio
async def test_namespace_isolation(cache: FileCache) -> None:
    """Same key in different namespaces are independent."""
    await cache.set("shared_key", "value_a", ttl=60, namespace="a")
    await cache.set("shared_key", "value_b", ttl=60, namespace="b")

    assert await cache.get("shared_key", namespace="a") == "value_a"
    assert await cache.get("shared_key", namespace="b") == "value_b"

    # Deleting from one namespace does not affect the other
    await cache.delete("shared_key", namespace="a")
    assert await cache.get("shared_key", namespace="a") is None
    assert await cache.get("shared_key", namespace="b") == "value_b"


@pytest.mark.asyncio
async def test_corrupt_json(cache: FileCache) -> None:
    """Corrupt JSON file is treated as a cache miss and deleted."""
    await cache.set("good", "value", ttl=60)
    path = cache._key_path("good", "default")

    # Corrupt the file
    path.write_text("not valid json {{{", encoding="utf-8")

    result = await cache.get("good")
    assert result is None

    # File should have been cleaned up
    assert not path.exists()


@pytest.mark.asyncio
async def test_concurrent_safety(tmp_path: Path) -> None:
    """Atomic writes prevent data corruption under concurrent access."""
    cache = FileCache(base_dir=tmp_path, default_ttl=300)

    async def writer(n: int) -> None:
        await cache.set("shared", {"writer": n}, ttl=60)

    # Run multiple writers concurrently
    await asyncio.gather(*(writer(i) for i in range(20)))

    # Value should be valid JSON (one of the writers' values)
    result = await cache.get("shared")
    assert result is not None
    assert "writer" in result
    assert isinstance(result["writer"], int)


@pytest.mark.asyncio
async def test_default_base_dir() -> None:
    """Default base_dir is ~/.pattern-stack/cache/."""
    cache = FileCache()
    expected = Path.home() / ".pattern-stack" / "cache"
    assert cache.base_dir == expected


@pytest.mark.asyncio
async def test_custom_base_dir(tmp_path: Path) -> None:
    """Constructor respects a custom base_dir."""
    custom = tmp_path / "my_cache"
    cache = FileCache(base_dir=custom, default_ttl=60)
    assert cache.base_dir == custom

    # Should create the directory on first write
    await cache.set("k", "v", ttl=60)
    assert custom.exists()


@pytest.mark.asyncio
async def test_custom_base_dir_as_string(tmp_path: Path) -> None:
    """Constructor accepts base_dir as a string."""
    custom = str(tmp_path / "string_cache")
    cache = FileCache(base_dir=custom, default_ttl=60)
    assert cache.base_dir == Path(custom)


@pytest.mark.asyncio
async def test_health_check(tmp_path: Path) -> None:
    """health_check returns True when base_dir is writable."""
    cache = FileCache(base_dir=tmp_path, default_ttl=60)
    assert await cache.health_check() is True


@pytest.mark.asyncio
async def test_health_check_unwritable(tmp_path: Path) -> None:
    """health_check returns False when base_dir is not writable."""
    # Use a path that cannot be created (nested under a file)
    blocker = tmp_path / "blocker"
    blocker.write_text("I am a file, not a directory", encoding="utf-8")
    cache = FileCache(base_dir=blocker / "subdir", default_ttl=60)
    assert await cache.health_check() is False


@pytest.mark.asyncio
async def test_metrics_tracking(tmp_path: Path) -> None:
    """Metrics are tracked when enable_metrics=True."""
    cache = FileCache(base_dir=tmp_path, default_ttl=300, enable_metrics=True)
    assert cache.metrics is not None

    # Set
    await cache.set("k", "v", ttl=60)
    stats = cache.get_metrics()
    assert stats is not None
    assert stats["sets"] == 1

    # Hit
    await cache.get("k")
    stats = cache.get_metrics()
    assert stats is not None
    assert stats["hits"] == 1

    # Miss
    await cache.get("missing")
    stats = cache.get_metrics()
    assert stats is not None
    assert stats["misses"] == 1

    # Delete
    await cache.delete("k")
    stats = cache.get_metrics()
    assert stats is not None
    assert stats["deletes"] == 1


@pytest.mark.asyncio
async def test_metrics_disabled_by_default(cache: FileCache) -> None:
    """Metrics are None when not explicitly enabled."""
    assert cache.metrics is None
    assert cache.get_metrics() is None


@pytest.mark.asyncio
async def test_metrics_expiration_tracked(tmp_path: Path) -> None:
    """Expired key increments expiration and miss counters."""
    base = datetime.now(UTC)
    cache = FileCache(base_dir=tmp_path, default_ttl=1, enable_metrics=True)

    with freeze_time(base):
        await cache.set("exp", "val", ttl=1)

    with freeze_time(base + timedelta(seconds=2)):
        result = await cache.get("exp")
        assert result is None

    stats = cache.get_metrics()
    assert stats is not None
    assert stats["expirations"] == 1
    assert stats["misses"] == 1


@pytest.mark.asyncio
async def test_key_sanitization(cache: FileCache) -> None:
    """Keys with filesystem-unsafe characters are sanitized."""
    unsafe_key = "user:123/data?query=1&foo=bar"
    await cache.set(unsafe_key, "safe_value", ttl=60)
    result = await cache.get(unsafe_key)
    assert result == "safe_value"


@pytest.mark.asyncio
async def test_key_sanitization_no_collision(cache: FileCache) -> None:
    """Keys that differ only in special vs underscore chars do not collide."""
    await cache.set("user:123", "colon_value", ttl=60)
    await cache.set("user_123", "underscore_value", ttl=60)

    assert await cache.get("user:123") == "colon_value"
    assert await cache.get("user_123") == "underscore_value"

    # Verify they map to different files
    path_colon = cache._key_path("user:123", "default")
    path_underscore = cache._key_path("user_123", "default")
    assert path_colon != path_underscore


@pytest.mark.asyncio
async def test_non_dict_json(cache: FileCache) -> None:
    """Valid JSON that is not a dict is treated as corrupt and removed."""
    await cache.set("victim", "value", ttl=60)
    path = cache._key_path("victim", "default")

    # Overwrite with a JSON list (valid JSON, but not the expected dict)
    path.write_text("[1, 2, 3]", encoding="utf-8")

    result = await cache.get("victim")
    assert result is None
    assert not path.exists()


@pytest.mark.asyncio
async def test_malformed_expires_at(cache: FileCache) -> None:
    """A dict with a malformed expires_at is treated as corrupt."""
    await cache.set("victim", "value", ttl=60)
    path = cache._key_path("victim", "default")

    # Overwrite with a dict whose expires_at is not a valid ISO date
    path.write_text('{"value": "v", "expires_at": "not-a-date"}', encoding="utf-8")

    result = await cache.get("victim")
    assert result is None
    assert not path.exists()


@pytest.mark.asyncio
async def test_json_not_serializable(cache: FileCache) -> None:
    """Non-serializable values raise TypeError."""

    class NotJSON:
        pass

    with pytest.raises(TypeError):
        await cache.set("bad", NotJSON(), ttl=10)


@pytest.mark.asyncio
async def test_overwrite_existing_key(cache: FileCache) -> None:
    """Setting the same key twice overwrites the value."""
    await cache.set("k", "first", ttl=60)
    await cache.set("k", "second", ttl=60)
    assert await cache.get("k") == "second"


@pytest.mark.asyncio
async def test_context_manager(cache: FileCache) -> None:
    """FileCache works as an async context manager."""
    async with cache as c:
        await c.set("ctx_key", "ctx_value", ttl=60)
        assert await c.get("ctx_key") == "ctx_value"

    # Data persists after context exit (files are on disk)
    assert await cache.get("ctx_key") == "ctx_value"
