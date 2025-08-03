"""Core type definitions for Pattern Stack framework."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class LayerType(str, Enum):
    """Enumeration of atomic architecture layers."""

    ATOMS = "atoms"
    FEATURES = "features"
    MOLECULES = "molecules"
    ORGANISMS = "organisms"

    @classmethod
    def get_hierarchy(cls) -> list["LayerType"]:
        """Get layers in hierarchical order (lowest to highest).

        Returns:
            List of layers from lowest (atoms) to highest (organisms)
        """
        return [cls.ATOMS, cls.FEATURES, cls.MOLECULES, cls.ORGANISMS]

    def can_import_from(self, other: "LayerType") -> bool:
        """Check if this layer can import from another layer.

        Args:
            other: The layer to check import permission for

        Returns:
            True if import is allowed, False otherwise
        """
        hierarchy = self.get_hierarchy()
        self_index = hierarchy.index(self)
        other_index = hierarchy.index(other)
        return other_index <= self_index


@dataclass
class ComponentMetadata:
    """Metadata for an atomic component."""

    name: str
    layer: LayerType | str  # Allow string for conversion
    module_path: str
    file_path: Path | str  # Allow string for conversion
    version: str = "0.1.0"
    description: str = ""
    dependencies: list[str] = field(default_factory=list)
    author: str = ""
    exports: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate metadata after initialization."""
        if not self.name:
            raise ValueError("Component name cannot be empty")
        # Convert string to LayerType if needed
        if isinstance(self.layer, str):
            self.layer = LayerType(self.layer)
        # Convert string to Path if needed
        if isinstance(self.file_path, str):
            self.file_path = Path(self.file_path)


@dataclass
class DomainConfig:
    """Configuration for a domain plugin."""

    name: str
    version: str
    description: str = ""
    author: str = ""
    dependencies: list[str] = field(default_factory=list)
    atoms: dict[str, Any] = field(default_factory=dict)
    features: dict[str, Any] = field(default_factory=dict)
    molecules: dict[str, Any] = field(default_factory=dict)
    organisms: dict[str, Any] = field(default_factory=dict)
    config: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate domain configuration."""
        if not self.name:
            raise ValueError("Domain name cannot be empty")
        if not self.version:
            raise ValueError("Domain version cannot be empty")
        if not self.name.replace("-", "_").isidentifier():
            raise ValueError(f"Invalid domain name: {self.name}")


@dataclass
class ValidationResult:
    """Result of architecture validation."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    file_count: int = 0
    files_validated: list[Path] = field(default_factory=list)
    validation_time: float = 0.0

    def add_error(self, error: str) -> None:
        """Add an error to the validation result.

        Args:
            error: Error message to add
        """
        self.errors.append(error)
        self.is_valid = False

    def add_warning(self, warning: str) -> None:
        """Add a warning to the validation result.

        Args:
            warning: Warning message to add
        """
        self.warnings.append(warning)

    def merge(self, other: "ValidationResult") -> None:
        """Merge another validation result into this one.

        Args:
            other: Another validation result to merge
        """
        self.is_valid = self.is_valid and other.is_valid
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        self.file_count += other.file_count
        self.files_validated.extend(other.files_validated)
        self.validation_time += other.validation_time

    @property
    def error_count(self) -> int:
        """Get the total number of errors."""
        return len(self.errors)

    @property
    def warning_count(self) -> int:
        """Get the total number of warnings."""
        return len(self.warnings)

    def get_summary(self) -> str:
        """Get a summary of the validation result.

        Returns:
            Human-readable summary of validation results
        """
        status = "PASSED" if self.is_valid else "FAILED"
        summary = f"Validation {status}\n"
        summary += f"Files validated: {self.file_count}\n"
        summary += f"Errors: {self.error_count}\n"
        summary += f"Warnings: {self.warning_count}\n"
        summary += f"Time: {self.validation_time:.2f}s"
        return summary
