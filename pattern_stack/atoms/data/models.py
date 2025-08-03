"""Base database models for Pattern Stack.

This module provides base classes for database models that combine
common mixins into convenient base classes for different use cases.
"""

from sqlalchemy.orm import DeclarativeBase

from pattern_stack.atoms.data.mixins import SoftDeleteMixin, TimestampMixin, UUIDMixin

# Export mixins for external use
__all__ = ["BaseModel", "SoftDeleteMixin", "TimestampMixin", "UUIDMixin"]


class BaseModel(UUIDMixin, TimestampMixin, SoftDeleteMixin, DeclarativeBase):
    """Base model class that includes all standard mixins.

    This class combines all the common mixins (UUID, Timestamp, SoftDelete)
    into a single base class that can be inherited by domain models.

    Features:
        - UUID primary key
        - Automatic timestamp tracking
        - Soft delete functionality
        - Standard string representations
    """

    def __repr__(self) -> str:
        """Return a string representation of the model instance."""
        return f"{self.__class__.__name__}(id={self.id})"

    def __str__(self) -> str:
        """Return a human-readable string representation."""
        return f"{self.__class__.__name__}(id={self.id})"
