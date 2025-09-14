"""Type definitions for cache subsystem.

Provides proper type annotations for cache decorators to avoid type: ignore comments.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

# For simpler cases where we don't need to preserve exact signatures
SyncFunc = TypeVar("SyncFunc", bound=Callable[..., Any])
AsyncFunc = TypeVar("AsyncFunc", bound=Callable[..., Awaitable[Any]])
