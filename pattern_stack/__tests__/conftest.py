"""Pytest configuration for repository tests.

This file ensures that performance benchmark tests are skipped cleanly
when the optional pytest-benchmark plugin is not available.
"""

from __future__ import annotations

import importlib.util
from typing import Any

import pytest


def pytest_collection_modifyitems(config: Any, items: list[Any]) -> None:
    """Skip benchmark-marked/tests using benchmark fixture if plugin missing."""
    have_benchmark = importlib.util.find_spec("pytest_benchmark") is not None
    if have_benchmark:
        return

    skip_reason = pytest.mark.skip(
        reason="pytest-benchmark not installed; skipping benchmark tests"
    )
    for item in items:
        if (
            "benchmark" in getattr(item, "fixturenames", [])
            or item.get_closest_marker("benchmark") is not None
        ):
            item.add_marker(skip_reason)
