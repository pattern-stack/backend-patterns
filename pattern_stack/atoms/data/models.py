"""Base database models for Pattern Stack.

This module provides base classes for database models that combine
common mixins into convenient base classes for different use cases.
"""

from typing import Any

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.mixins import SoftDeleteMixin, TimestampMixin, UUIDMixin

# Export mixins for external use
__all__ = ["BaseModel", "SoftDeleteMixin", "TimestampMixin", "UUIDMixin"]


class BaseModel(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Base model class that includes all standard mixins.

    This class combines all the common mixins (UUID, Timestamp, SoftDelete)
    into a single base class that can be inherited by domain models.

    Features:
        - UUID primary key
        - Automatic timestamp tracking
        - Soft delete functionality
        - Standard string representations
        - Field() descriptor support for declarative syntax
    """

    __abstract__ = True

    # Allow Field instances without Mapped[] annotations
    # Fields are transformed to Columns in __init_subclass__
    __allow_unmapped__ = True

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Process Field instances when subclass is created."""
        # Import Field at runtime to avoid circular imports
        from pattern_stack.atoms.patterns.fields import Field

        # Transform Field instances to Columns BEFORE calling super()
        # This ensures columns exist when SQLAlchemy processes __table_args__
        for attr_name in list(vars(cls).keys()):
            attr_value = getattr(cls, attr_name)
            if isinstance(attr_value, Field):
                # Transform Field to Column and set it
                column = attr_value.to_column(attr_name)
                setattr(cls, attr_name, column)

                # Remove the type annotation to prevent SQLAlchemy from trying to process it
                # The Column object contains all the type information we need
                if hasattr(cls, "__annotations__") and attr_name in cls.__annotations__:
                    del cls.__annotations__[attr_name]

        # Now call super() which triggers SQLAlchemy's declarative machinery
        super().__init_subclass__(**kwargs)

    def __repr__(self) -> str:
        """Return a string representation of the model instance."""
        return f"{self.__class__.__name__}(id={self.id})"

    def __str__(self) -> str:
        """Return a human-readable string representation."""
        return f"{self.__class__.__name__}(id={self.id})"
