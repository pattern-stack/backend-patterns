"""Base schema classes for typed JSON fields."""

from typing import Any

from pydantic import BaseModel, ConfigDict


class TypedJSONSchema(BaseModel):
    """Base class for all typed JSON schemas in Pattern Stack.

    This provides a common configuration and interface for all schemas
    used to replace untyped JSON dictionary fields in patterns.
    """

    model_config = ConfigDict(
        # Allow using from_attributes for ORM models
        from_attributes=True,
        # Validate on assignment for immediate feedback
        validate_assignment=True,
        # Use enum values directly
        use_enum_values=True,
        # Serialize with JSON-compatible types
        json_encoders={
            # Add custom encoders as needed
        },
        # Allow extra fields by default for flexibility
        extra="allow",
    )

    def update(self, **kwargs: Any) -> None:
        """Update multiple fields at once with validation.

        Args:
            **kwargs: Field values to update

        Raises:
            ValidationError: If any field fails validation
        """
        for key, value in kwargs.items():
            setattr(self, key, value)
