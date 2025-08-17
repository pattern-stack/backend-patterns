"""DBPattern - Database-enabled pattern base class.

DBPattern extends BasePattern to add SQLAlchemy ORM support, providing
automatic column generation from Pydantic schemas and database persistence.
"""

import logging
from abc import abstractmethod
from datetime import UTC, datetime
from functools import cached_property
from threading import Lock
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict
from sqlalchemy import DateTime, text
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.mixins import UUIDMixin


class DBPattern(UUIDMixin, Base):
    """Database-enabled pattern with SQLAlchemy support.

    This class intentionally does NOT inherit from BasePattern to avoid
    metaclass conflicts. It provides similar functionality but for
    database-enabled patterns.

    Provides:
    - SQLAlchemy ORM mapping
    - UUID primary key (from UUIDMixin)
    - Automatic timestamps (created_at, updated_at)
    - Auto-generation of columns from Pydantic Config
    - Database persistence methods
    - Pattern registry
    - Pydantic validation
    """

    __abstract__ = True  # Mark as abstract for SQLAlchemy

    # Thread-safe pattern registry (shared with BasePattern if needed)
    _registry_lock: ClassVar[Lock] = Lock()
    _registry: ClassVar[dict[str, type["DBPattern"]]] = {}

    # Default Pydantic config for patterns
    class Config(BaseModel):
        """Default Pydantic model for pattern fields.

        Override this in subclasses to define your pattern's fields.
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

    # Core timestamp columns
    @declared_attr
    def created_at(cls) -> Mapped[datetime]:  # noqa: N805
        """Timestamp when the record was created."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(UTC),
            server_default=text("CURRENT_TIMESTAMP"),
        )

    @declared_attr
    def updated_at(cls) -> Mapped[datetime]:  # noqa: N805
        """Timestamp when the record was last updated."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(UTC),
            onupdate=lambda: datetime.now(UTC),
            server_default=text("CURRENT_TIMESTAMP"),
        )

    def __init__(self, **data: Any) -> None:
        """Initialize with Pydantic validation and timestamp setup."""
        # Validate data through Pydantic
        config = self.Config(**data)
        # Store validated data as attributes
        for key, value in config.model_dump().items():
            setattr(self, key, value)

        # Call SQLAlchemy's init
        super().__init__()

        # Initialize timestamps if not set
        now = datetime.now(UTC)
        if not hasattr(self, "created_at") or self.created_at is None:
            self.created_at = now
        if not hasattr(self, "updated_at") or self.updated_at is None:
            self.updated_at = now

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Auto-generate SQLAlchemy columns from Pydantic Config."""
        # Don't process abstract classes or the base DBPattern itself
        if cls.__name__ == "DBPattern":
            super().__init_subclass__(**kwargs)
            return

        meta = getattr(cls, "Meta", None)
        if meta and getattr(meta, "abstract", False):
            super().__init_subclass__(**kwargs)
            return

        # Also check SQLAlchemy's __abstract__
        if getattr(cls, "__abstract__", False):
            super().__init_subclass__(**kwargs)
            return

        # Auto-generate table name if needed BEFORE calling super
        if not hasattr(cls, "__tablename__"):
            # Generate table name from class name
            name = cls.__name__.replace("Pattern", "").replace("DB", "")
            # Remove any unique suffix added by pattern_factory
            if "_" in name and len(name.split("_")[-1]) == 8:
                # Check if last part is a hex string (UUID suffix)
                try:
                    int(name.split("_")[-1], 16)
                    name = "_".join(name.split("_")[:-1])
                except ValueError:
                    pass
            cls.__tablename__ = f"{name.lower()}s"
            logging.debug(f"Generated table name: {cls.__tablename__}")

        # Auto-generate columns from Pydantic Config BEFORE calling super
        if hasattr(cls, "Config") and issubclass(cls.Config, BaseModel):
            cls._generate_columns_from_pydantic()

        # NOW call parent __init_subclass__ - this will trigger SQLAlchemy mapping
        super().__init_subclass__(**kwargs)

        # Register the pattern AFTER everything is set up
        cls._register_pattern()

    @classmethod
    def _generate_columns_from_pydantic(cls) -> None:
        """Generate SQLAlchemy columns from Pydantic model fields."""
        from pattern_stack.atoms.patterns.utils import (
            generate_column_from_pydantic_field,
        )

        # Get the Pydantic model
        config_class = cls.Config

        # Skip if it's the base Config class
        if config_class.__name__ == "Config" and not config_class.model_fields:
            return

        # Generate columns for each Pydantic field
        for field_name, field_info in config_class.model_fields.items():
            # Skip if column already exists (allows manual override)
            if hasattr(cls, field_name):
                continue

            # Generate and set the column
            try:
                column = generate_column_from_pydantic_field(field_name, field_info)
                setattr(cls, field_name, column)
                logging.debug(f"Generated column {field_name} for {cls.__name__}")
            except Exception as e:
                logging.warning(f"Could not generate column for {field_name}: {e}")

    def update_from_dict(self, data: dict[str, Any]) -> None:
        """Update pattern from dictionary with validation.

        Args:
            data: Dictionary of field values to update
        """
        # Validate through Pydantic
        current_data = self.to_dict()
        current_data.update(data)
        config = self.Config(**current_data)

        # Update attributes
        for key, value in config.model_dump().items():
            setattr(self, key, value)

        # Update timestamp
        self.updated_at = datetime.now(UTC)

    @abstractmethod
    def validate(self) -> None:
        """Validate the pattern instance with business logic.

        Must be implemented by subclasses.

        Raises:
            ValidationError: If validation fails
        """

    @cached_property
    def pattern_type(self) -> str:
        """Return the pattern type name."""
        name = self.__class__.__name__.replace("Pattern", "").replace("DB", "")
        # Remove any unique suffix added by pattern_factory (8 hex chars after underscore)
        if "_" in name and len(name.split("_")[-1]) == 8:
            # Check if last part is a hex string (UUID suffix)
            try:
                int(name.split("_")[-1], 16)
                name = "_".join(name.split("_")[:-1])
            except ValueError:
                pass
        return name.lower()

    def to_dict(self) -> dict[str, Any]:
        """Convert pattern to dictionary."""
        # Re-validate current state
        config = self.Config(
            **{
                key: getattr(self, key)
                for key in self.Config.model_fields
                if hasattr(self, key)
            }
        )
        return config.model_dump()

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

    def __repr__(self) -> str:
        """Return string representation with ID."""
        id_str = f"id={self.id}" if hasattr(self, "id") else "id=None"
        return f"{self.__class__.__name__}({id_str}, type={self.pattern_type})"
