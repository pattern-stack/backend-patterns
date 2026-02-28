"""File-based cache backend with JSON storage.

This backend persists cache values as JSON files on disk, making it suitable
for scenarios where data should survive process restarts without requiring
an external service like Redis.

Storage layout:
    {base_dir}/{namespace}/{key}.json
    Each file contains: {"value": <serialized>, "expires_at": "ISO8601"}
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pattern_stack.atoms.cache.base import CacheBase
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)

_DEFAULT_BASE_DIR = Path.home() / ".pattern-stack" / "cache"

# Characters safe for filesystem keys: alphanumeric, dash, dot
_SAFE_CHARS = re.compile(r"[a-zA-Z0-9\-.]")


def _sanitize_key(key: str) -> str:
    """Encode key to a collision-free filesystem-safe string.

    Safe characters (alphanumeric, dash, dot) are kept as-is for readability.
    Unsafe characters are hex-encoded as ``_XX`` (where XX is the hex byte value)
    to guarantee uniqueness -- e.g. ``user:123`` becomes ``user_3a123`` while
    ``user_123`` stays ``user_5f123``, preventing silent collisions.
    """
    parts: list[str] = []
    for char in key:
        if _SAFE_CHARS.match(char):
            parts.append(char)
        else:
            # Hex-encode each byte of the character
            for byte in char.encode("utf-8"):
                parts.append(f"_{byte:02x}")
    return "".join(parts)


class FileCache(CacheBase):
    """Disk-backed cache using JSON files with TTL support."""

    def __init__(
        self,
        base_dir: str | Path | None = None,
        default_ttl: int = 300,
        enable_metrics: bool = False,
    ) -> None:
        super().__init__()
        self.base_dir = Path(base_dir) if base_dir is not None else _DEFAULT_BASE_DIR
        self.default_ttl = default_ttl  # seconds

        # Initialize metrics if enabled
        if enable_metrics:
            from pattern_stack.atoms.cache.metrics import CacheMetrics

            self.metrics = CacheMetrics()

    def _key_path(self, key: str, namespace: str) -> Path:
        """Build the file path for a cache entry."""
        safe_key = _sanitize_key(key)
        safe_ns = _sanitize_key(namespace)
        return self.base_dir / safe_ns / f"{safe_key}.json"

    def _namespace_dir(self, namespace: str) -> Path:
        """Build the directory path for a namespace."""
        safe_ns = _sanitize_key(namespace)
        return self.base_dir / safe_ns

    def _now(self) -> datetime:
        return datetime.now(UTC)

    async def get(self, key: str, namespace: str = "default") -> Any | None:
        path = self._key_path(key, namespace)

        if not path.exists():
            if self.metrics:
                self.metrics.increment_miss()
            return None

        try:
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)

            if not isinstance(data, dict):
                raise ValueError("Cache file is not a JSON object")

            # Check expiration
            expires_at_str = data.get("expires_at")
            if expires_at_str is not None:
                expires_at = datetime.fromisoformat(expires_at_str)
                if expires_at <= self._now():
                    # Expired - remove file and treat as miss
                    with contextlib.suppress(OSError):
                        path.unlink(missing_ok=True)
                    if self.metrics:
                        self.metrics.increment_expiration()
                        self.metrics.increment_miss()
                    return None

            if self.metrics:
                self.metrics.increment_hit()
            return data.get("value")
        except (
            json.JSONDecodeError,
            OSError,
            AttributeError,
            TypeError,
            ValueError,
        ) as exc:
            logger.warning(f"Corrupt or unreadable cache file {path}: {exc}")
            # Treat as cache miss, remove the bad file
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
            if self.metrics:
                self.metrics.increment_miss()
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
        namespace: str = "default",
    ) -> None:
        ttl_seconds = ttl if ttl is not None else self.default_ttl
        expires_at = self._now() + timedelta(seconds=ttl_seconds)

        path = self._key_path(key, namespace)

        # Serialize to JSON
        try:
            payload = json.dumps(
                {
                    "value": value,
                    "expires_at": expires_at.isoformat(),
                },
                ensure_ascii=False,
            )
        except (TypeError, ValueError) as exc:
            raise TypeError(
                f"Value for key '{key}' is not JSON-serializable; store JSON-safe values only"
            ) from exc

        # Ensure namespace directory exists
        path.parent.mkdir(parents=True, exist_ok=True)

        # Atomic write: write to temp file then rename
        fd, tmp_path = tempfile.mkstemp(
            dir=str(path.parent),
            suffix=".tmp",
        )
        closed = False
        try:
            os.write(fd, payload.encode("utf-8"))
            os.close(fd)
            closed = True
            # Atomic rename on POSIX (same filesystem guaranteed by mkstemp dir)
            os.replace(tmp_path, str(path))
        except Exception:
            # Close fd if not already closed
            if not closed:
                with contextlib.suppress(OSError):
                    os.close(fd)
            # Clean up temp file on failure
            with contextlib.suppress(OSError):
                os.unlink(tmp_path)
            raise

        if self.metrics:
            self.metrics.increment_set()

    async def delete(self, key: str, namespace: str = "default") -> bool:
        path = self._key_path(key, namespace)
        if not path.exists():
            return False
        try:
            path.unlink()
            if self.metrics:
                self.metrics.increment_delete()
            return True
        except OSError:
            return False

    async def clear(self, namespace: str | None = None) -> None:
        if namespace is not None:
            ns_dir = self._namespace_dir(namespace)
            if ns_dir.exists():
                shutil.rmtree(ns_dir)
            return

        # Clear all namespaces: remove all subdirectories under base_dir
        if not self.base_dir.exists():
            return
        for child in self.base_dir.iterdir():
            if child.is_dir():
                shutil.rmtree(child)

    async def health_check(self) -> bool:
        """Verify base_dir is writable."""
        try:
            self.base_dir.mkdir(parents=True, exist_ok=True)
            # Write a temp file to verify writability
            test_file = self.base_dir / "__health_check__"
            test_file.write_text("ok", encoding="utf-8")
            test_file.unlink()
            return True
        except OSError:
            return False
