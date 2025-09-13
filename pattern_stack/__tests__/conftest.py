"""Pytest configuration for repository tests.

This file ensures that performance benchmark tests are skipped cleanly
when the optional pytest-benchmark plugin is not available, and it also
loads the Pattern Stack pytest plugin to ensure BasePattern test mode is
enabled consistently.
"""

from __future__ import annotations

import importlib.util
from typing import Any

import pytest

# Load project plugin so BasePattern test mode is enabled per-test
pytest_plugins = [
    "pattern_stack.testing.pytest_plugin",
]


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
