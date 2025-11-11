"""Pytest configuration for repository tests.

This file ensures that performance benchmark tests are skipped cleanly
when the optional pytest-benchmark plugin is not available, and it also
loads the Pattern Stack pytest plugin to ensure BasePattern test mode is
enabled consistently.
"""

from __future__ import annotations

import importlib.util
from typing import Any
from uuid import uuid4

import pytest

# Load project plugin so BasePattern test mode is enabled per-test
pytest_plugins = [
    "pattern_stack.testing.pytest_plugin",
]


# API Facade Testing Fixtures


@pytest.fixture
def public_viewer():
    """Create public viewer (anonymous) for permission tests."""
    return {"role": "public", "user_id": None}


@pytest.fixture
def owner_viewer():
    """Create owner viewer for permission tests."""
    user_id = uuid4()
    return {"role": "owner", "user_id": user_id, "owned_entity_id": user_id}


@pytest.fixture
def admin_viewer():
    """Create admin viewer for permission tests."""
    return {"role": "admin", "user_id": uuid4(), "is_admin": True}


@pytest.fixture
def internal_viewer():
    """Create internal viewer (system) for permission tests."""
    return {"role": "internal", "user_id": None, "is_system": True}


@pytest.fixture
def test_entity_data():
    """Create test entity data with all permission levels."""
    return {
        "id": uuid4(),
        "email": "test@example.com",  # Public
        "name": "Test User",  # Public
        "phone": "+1234567890",  # Owner
        "address": "123 Test St",  # Owner
        "ssn": "123-45-6789",  # Admin
        "credit_score": 750,  # Admin
        "internal_notes": "Test notes",  # Internal
    }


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
