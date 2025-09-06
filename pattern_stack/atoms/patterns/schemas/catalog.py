"""Schemas for CatalogPattern JSON fields."""

from pydantic import Field, field_validator

from pattern_stack.atoms.patterns.schemas.base import TypedJSONSchema


class Dimensions(TypedJSONSchema):
    """Physical dimensions schema for catalog items."""

    length: float | None = Field(None, ge=0, description="Length in centimeters")
    width: float | None = Field(None, ge=0, description="Width in centimeters")
    height: float | None = Field(None, ge=0, description="Height in centimeters")

    @field_validator("length", "width", "height")
    @classmethod
    def validate_positive(cls, v: float | None) -> float | None:
        """Ensure dimensions are positive."""
        if v is not None and v < 0:
            raise ValueError("Dimensions must be positive")
        return v

    @property
    def volume(self) -> float | None:
        """Calculate volume if all dimensions are present."""
        if self.length and self.width and self.height:
            return self.length * self.width * self.height
        return None


class Tags(TypedJSONSchema):
    """Tags schema for catalog items."""

    tags: list[str] = Field(default_factory=list)

    def add_tag(self, tag: str) -> None:
        """Add a tag if not already present."""
        if tag and tag not in self.tags:
            self.tags.append(tag)

    def remove_tag(self, tag: str) -> None:
        """Remove a tag if present."""
        if tag in self.tags:
            self.tags.remove(tag)

    def has_tag(self, tag: str) -> bool:
        """Check if a tag is present."""
        return tag in self.tags
