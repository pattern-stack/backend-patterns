"""BasePattern abstract class for all Pattern Stack patterns.

BasePattern provides the common foundation that all patterns inherit from,
including core fields, pattern registration, and service generation hooks.
"""

from datetime import UTC, datetime
from typing import Any, ClassVar

from sqlalchemy import DateTime, event, text
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.mixins import UUIDMixin
from pattern_stack.atoms.patterns.fields import Field


class BasePattern(UUIDMixin, Base):
    """Abstract base class for all Pattern Stack patterns.

    BasePattern provides the core functionality shared by all patterns:
    - Common fields (id via UUIDMixin, created_at, updated_at)
    - Pattern registration and service generation
    - Field processing (transforms Field instances to SQLAlchemy columns)
    - Pattern configuration processing

    Each pattern type (EventPattern, CatalogPattern, etc.) extends this
    base and adds its specific behavior.

    Example:
        >>> class MyPattern(BasePattern):
        ...     class Pattern:
        ...         entity = "my_entity"
        ...         features = ["audit", "validation"]
        ...
        ...     name = Field(str, required=True)
    """

    __abstract__ = True

    # Registry of all pattern subclasses
    _registry: ClassVar[dict[str, type["BasePattern"]]] = {}
    _services: ClassVar[dict[str, Any]] = {}

    # Core columns provided by BasePattern
    # Note: id is inherited from UUIDMixin for consistency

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

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Process Field instances and register pattern when subclassed."""
        super().__init_subclass__(**kwargs)

        # Don't process abstract classes
        if cls.__dict__.get("__abstract__", False):
            return

        # Transform Field instances to Columns
        for attr_name in list(cls.__dict__.keys()):
            attr_value = getattr(cls, attr_name)
            if isinstance(attr_value, Field):
                # Transform Field to Column and set it
                column = attr_value.to_column(attr_name)
                setattr(cls, attr_name, column)

        # Register pattern if it has Pattern inner class
        if hasattr(cls, "Pattern"):
            cls._register_pattern()

        # Set up event listeners for timestamp initialization
        @event.listens_for(cls, "init")
        def init_timestamps(target: Any, args: Any, kwargs: dict[str, Any]) -> None:
            """Initialize timestamps if not provided."""
            current_time = datetime.now(UTC)
            if not hasattr(target, "created_at") or target.created_at is None:
                target.created_at = current_time
            if not hasattr(target, "updated_at") or target.updated_at is None:
                target.updated_at = current_time

    @classmethod
    def _register_pattern(cls) -> None:
        """Register this pattern and generate associated components."""
        # Skip if already registered
        if cls.__name__ in cls._registry:
            return

        # Register in the pattern registry
        cls._registry[cls.__name__] = cls

        # Get pattern configuration
        pattern_config = cls.Pattern.__dict__ if hasattr(cls, "Pattern") else {}

        # Auto-generate table name if not set
        if not hasattr(cls, "__tablename__"):
            entity = pattern_config.get("entity", cls.__name__.lower())
            cls.__tablename__ = f"{entity}s"

        # TODO: Generate service class
        # TODO: Generate schemas
        # TODO: Generate API endpoints

    @property
    def pattern_type(self) -> str:
        """Return the pattern type name (e.g., 'event', 'catalog')."""
        name = self.__class__.__name__.replace("Pattern", "")
        # Remove any unique suffix added by pattern_factory (8 hex chars after underscore)
        if "_" in name and len(name.split("_")[-1]) == 8:
            # Check if last part is a hex string (UUID suffix)
            try:
                int(name.split("_")[-1], 16)
                name = "_".join(name.split("_")[:-1])
            except ValueError:
                pass
        return name.lower()

    def __repr__(self) -> str:
        """Return string representation of the pattern instance."""
        return f"{self.__class__.__name__}(id={self.id}, type={self.pattern_type})"

    def validate(self) -> None:
        """Validate the pattern instance.

        Override this method in subclasses to add custom validation logic.
        This is called automatically before save operations.
        """
        pass  # noqa: PIE790
