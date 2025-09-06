"""Base schema classes for typed JSON fields."""

from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from pattern_stack.atoms.config.settings import get_settings


def _build_model_config() -> ConfigDict:
    """Compute Pydantic model config from env-driven settings.

    Supports modes: strict | normal | off.
    Falls back to boolean TYPED_JSON_VALIDATE_ASSIGNMENT for back-compat.
    """
    settings = get_settings()

    # Back-compat mapping if boolean is provided
    legacy = getattr(settings, "TYPED_JSON_VALIDATE_ASSIGNMENT", None)
    mode = getattr(settings, "TYPED_JSON_VALIDATION_MODE", "normal")

    if legacy is not None:
        mode = "normal" if bool(legacy) else "off"

    validate_assignment = True
    extra_behavior: Literal["allow", "ignore", "forbid"] | None = None

    if mode == "strict":
        validate_assignment = True
        extra_behavior = "forbid"
    elif mode == "off":
        validate_assignment = False
        extra_behavior = "allow"
    else:  # normal
        validate_assignment = True
        extra_behavior = "allow"

    return ConfigDict(
        from_attributes=True,
        validate_assignment=validate_assignment,
        use_enum_values=True,
        json_encoders={},
        extra=extra_behavior,  # allow by default; forbid in strict mode
    )


class TypedJSONSchema(BaseModel):
    """Base class for all typed JSON schemas in Pattern Stack.

    - Provides env-driven validation modes (strict | normal | off)
    - Tracks schema version for upgrade/migration paths
    - Supplies a small convenience `update()` for bulk field changes
    """

    # Class-level version (bump in subclasses when schema changes)
    _schema_version: ClassVar[int] = 1

    # Persisted with the payload for mixed-version environments
    schema_version: int = Field(
        default=1,
        ge=1,
        description="Schema version of this payload",
    )

    # Runtime-configured Pydantic behavior
    model_config = _build_model_config()

    @model_validator(mode="before")
    @classmethod
    def _upgrade_if_needed(cls, data: Any) -> Any:
        """Optionally upgrade incoming dicts to the current schema version.

        If the payload contains an older `schema_version`, call `upgrade` to
        transform the data before validation. Non-dict inputs are returned.
        """
        if isinstance(data, dict):
            try:
                from_version = int(data.get("schema_version") or 1)
            except (TypeError, ValueError):
                from_version = 1
            if from_version < cls._schema_version:
                try:
                    return cls.upgrade(data, from_version)
                except Exception:
                    # If upgrade fails, proceed with original data to avoid breaking reads
                    return data
        return data

    @model_validator(mode="after")
    def _ensure_current_version(self) -> "TypedJSONSchema":
        """Ensure instances carry the current class schema version."""
        object.__setattr__(self, "schema_version", type(self)._schema_version)
        return self

    @classmethod
    def upgrade(cls, data: dict[str, Any], from_version: int) -> dict[str, Any]:
        """Upgrade a payload dict from a previous version to current.

        Subclasses can override to transform fields when bumping versions.
        Default implementation sets `schema_version` to the current version.
        """
        # Copy to avoid mutating caller's reference
        upgraded = dict(data)
        upgraded["schema_version"] = cls._schema_version
        return upgraded

    def update(self, **kwargs: Any) -> None:
        """Update multiple fields at once with validation."""
        for key, value in kwargs.items():
            setattr(self, key, value)
