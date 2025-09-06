"""Tests for env-driven typed JSON validation modes.

These tests verify the behavior of strict | normal | off modes with
respect to extras handling and assignment-time validation.
"""

from __future__ import annotations

import os
from typing import Any

import pytest
from pydantic import Field, ValidationError

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.patterns.schemas import base as base_schemas
from pattern_stack.atoms.patterns.schemas.base import TypedJSONSchema


def _reset_settings_env(mode: str | None) -> None:
    """Set validation mode env and clear cached settings."""
    if mode is None:
        os.environ.pop("TYPED_JSON_VALIDATION_MODE", None)
    else:
        os.environ["TYPED_JSON_VALIDATION_MODE"] = mode
    # Clear cached settings so new env takes effect
    get_settings.cache_clear()  # type: ignore[attr-defined]


def _make_schema_for_mode() -> type[TypedJSONSchema]:
    """Create a fresh schema class that binds model_config at definition time."""

    class ModeSchema(TypedJSONSchema):
        model_config = base_schemas._build_model_config()  # type: ignore[attr-defined]

        currency: str = Field(pattern=r"^[A-Z]{3}$")

    return ModeSchema


@pytest.mark.unit
def test_strict_mode_forbids_extras_and_validates_assignment(monkeypatch: Any) -> None:
    _reset_settings_env("strict")
    schema = _make_schema_for_mode()

    # Extras forbidden on initialization
    with pytest.raises(ValidationError):
        schema(currency="USD", extra_field=123)  # type: ignore[call-arg]

    # Assignment validates immediately
    s = schema(currency="USD")
    with pytest.raises(ValidationError):
        s.currency = "US"  # invalid (not 3 letters)


@pytest.mark.unit
def test_normal_mode_allows_extras_and_validates_assignment(monkeypatch: Any) -> None:
    _reset_settings_env("normal")
    schema = _make_schema_for_mode()

    # Extras allowed
    s = schema(currency="USD", extra_field=123)  # type: ignore[call-arg]
    # Assignment validates immediately
    with pytest.raises(ValidationError):
        s.currency = "US"


@pytest.mark.unit
def test_off_mode_allows_extras_and_skips_assignment_validation(
    monkeypatch: Any,
) -> None:
    _reset_settings_env("off")
    schema = _make_schema_for_mode()

    # Extras allowed
    s = schema(currency="USD", extra_field=123)  # type: ignore[call-arg]

    # Invalid assignment does NOT raise (validate_assignment=False)
    s.currency = "US"
    assert s.currency == "US"
