"""BasePattern abstract class for all Pattern Stack patterns.

BasePattern provides the common foundation that all patterns inherit from,
WITHOUT forcing database dependencies. Patterns can optionally use DBPattern
for database persistence.
"""

import logging
from abc import ABC, abstractmethod
from functools import cached_property
from threading import Lock
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict


class BasePattern(ABC):
    """Abstract base class providing core pattern functionality.

    This pure Python base class provides:
    - Pattern registration
    - Pydantic-based validation
    - Pattern configuration via inner classes
    - Service generation hooks

    Does NOT include:
    - Database dependencies (use DBPattern for that)
    - SQLAlchemy columns
    - Persistence logic
    """

    # Thread-safe pattern registry
    _registry_lock: ClassVar[Lock] = Lock()
    _registry: ClassVar[dict[str, type["BasePattern"]]] = {}

    class Config(BaseModel):
        """Pydantic model for pattern fields and validation.

        Override this in subclasses to define your pattern's fields.
        These will be used for validation and can be auto-converted
        to SQLAlchemy columns in DBPattern.
        """

        model_config = ConfigDict(
            validate_assignment=True,
            arbitrary_types_allowed=True,
        )

    class Meta:
        """Pattern configuration.

        Override this in subclasses to configure pattern behavior.
        """

        abstract = False

    def __init__(self, **data: Any) -> None:
        """Initialize pattern with data validation via Pydantic."""
        # Validate data through Pydantic
        config = self.Config(**data)
        # Store validated data as attributes
        for key, value in config.model_dump().items():
            setattr(self, key, value)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Register pattern when subclassed."""
        super().__init_subclass__(**kwargs)

        # Don't register abstract patterns
        meta = getattr(cls, "Meta", None)
        if meta and getattr(meta, "abstract", False):
            return

        # Register pattern
        cls._register_pattern()

    @classmethod
    def _register_pattern(cls) -> None:
        """Register this pattern in the global registry."""
        with cls._registry_lock:
            if cls.__name__ in cls._registry:
                logging.warning(
                    f"Pattern {cls.__name__} already registered. Overwriting."
                )
            cls._registry[cls.__name__] = cls
            logging.debug(f"Registered pattern: {cls.__name__}")

    @abstractmethod
    def validate(self) -> None:
        """Validate the pattern instance with business logic.

        This is for custom business validation beyond Pydantic's
        field validation. Called before saving/processing.

        Raises:
            ValidationError: If validation fails
        """

    @cached_property
    def pattern_type(self) -> str:
        """Return the pattern type name.

        Returns:
            The pattern type (e.g., 'event', 'catalog', 'actor')
        """
        return self.__class__.__name__.replace("Pattern", "").lower()

    def to_dict(self) -> dict[str, Any]:
        """Convert pattern to dictionary.

        Returns validated data as a dictionary.
        """
        # Re-validate current state
        config = self.Config(
            **{
                key: getattr(self, key)
                for key in self.Config.model_fields
                if hasattr(self, key)
            }
        )
        return config.model_dump()

    def __repr__(self) -> str:
        """Return string representation of the pattern."""
        attrs = ", ".join(f"{k}={v!r}" for k, v in self.to_dict().items())
        return f"{self.__class__.__name__}({attrs})"
