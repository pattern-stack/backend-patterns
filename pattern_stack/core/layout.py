"""Project Layout Detection and Discovery.

This module provides pluggable architecture detection for Pattern Stack projects.
Different layout configurations can be defined and the system will detect which
one matches a given project.

Architecture:
    LayoutConfig - Protocol defining what a layout configuration must provide
    PatternStackLayout - The canonical Pattern Stack layout (aloevera-style)
    ProjectLayout - Runtime instance with discovered paths and methods
    detect_layout() - Auto-detect which layout config matches a project
"""

from __future__ import annotations

import ast
import importlib
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from pattern_stack.core.types import ValidationResult


# =============================================================================
# Feature/Model Info
# =============================================================================


@dataclass
class FeatureInfo:
    """Metadata about a discovered feature."""

    name: str
    path: Path
    has_models: bool = False
    has_service: bool = False
    has_schemas: bool = False
    model_classes: list[str] = field(default_factory=list)


@dataclass
class ModelInfo:
    """Metadata about a discovered model class."""

    name: str
    feature: str
    module_path: str
    file_path: Path


# =============================================================================
# Layout Configuration Protocol
# =============================================================================


@runtime_checkable
class LayoutConfig(Protocol):
    """Protocol for pluggable architecture layouts.

    Implement this protocol to define a new architecture style.
    The system will try each registered config to detect which one
    matches a given project.

    Example:
        class MonorepoLayout:
            name = "monorepo"
            description = "Monorepo with packages/ directory"
            app_root_candidates = ["packages/backend"]
            ...
    """

    # Identity
    name: str
    description: str

    # Detection patterns
    app_root_candidates: list[str]  # ["app", "src", "application"]
    backend_dir: str  # "backend"
    frontend_dir: str  # "frontend"

    # Backend layer directories (relative to backend root)
    features_dir: str  # "features"
    molecules_dir: str  # "molecules"
    organisms_dir: str  # "organisms"
    seeds_dir: str  # "seeds"

    # Feature structure
    feature_model_file: str  # "models.py"
    feature_service_file: str  # "service.py"
    feature_schemas_dir: str  # "schemas"

    def matches(self, project_root: Path) -> bool:
        """Check if this layout matches the given project."""
        ...

    def build_layout(self, project_root: Path) -> "ProjectLayout":
        """Build a ProjectLayout instance for this project."""
        ...


# =============================================================================
# Pattern Stack Layout (Canonical - Aloevera Style)
# =============================================================================


class PatternStackLayout:
    """The canonical Pattern Stack layout based on aloevera.

    Structure:
        app/
        ├── backend/
        │   ├── main.py
        │   ├── features/
        │   │   └── {name}/
        │   │       ├── models.py
        │   │       ├── service.py
        │   │       └── schemas/
        │   ├── molecules/
        │   │   ├── {entity}.py
        │   │   └── workflows/
        │   ├── organisms/
        │   │   └── rest/
        │   └── seeds/
        └── frontend/
            └── src/
    """

    name = "pattern-stack"
    description = "Pattern Stack atomic architecture (aloevera-style)"

    # Detection patterns
    app_root_candidates = ["app", "src", "application"]
    backend_dir = "backend"
    frontend_dir = "frontend"

    # Backend layers
    features_dir = "features"
    molecules_dir = "molecules"
    organisms_dir = "organisms"
    seeds_dir = "seeds"

    # Feature structure
    feature_model_file = "models.py"
    feature_service_file = "service.py"
    feature_schemas_dir = "schemas"

    def matches(self, project_root: Path) -> bool:
        """Check if project matches Pattern Stack layout."""
        for candidate in self.app_root_candidates:
            app_root = project_root / candidate
            backend = app_root / self.backend_dir

            # Must have backend/features/ to be Pattern Stack
            if backend.exists() and (backend / self.features_dir).exists():
                return True

        return False

    def build_layout(self, project_root: Path) -> "ProjectLayout":
        """Build ProjectLayout for Pattern Stack project."""
        # Find the app root
        app_root = None
        for candidate in self.app_root_candidates:
            candidate_path = project_root / candidate
            backend = candidate_path / self.backend_dir
            if backend.exists() and (backend / self.features_dir).exists():
                app_root = candidate_path
                break

        if app_root is None:
            raise ValueError(f"Could not find app root in {project_root}")

        backend_root = app_root / self.backend_dir

        return ProjectLayout(
            config=self,
            project_root=project_root,
            app_root=app_root,
            backend_root=backend_root,
            frontend_root=app_root / self.frontend_dir,
            features_dir=backend_root / self.features_dir,
            molecules_dir=backend_root / self.molecules_dir,
            organisms_dir=backend_root / self.organisms_dir,
            seeds_dir=backend_root / self.seeds_dir,
        )


# =============================================================================
# Layout Registry
# =============================================================================


# Registry of available layout configurations
# Add new layouts here as they are implemented
LAYOUT_CONFIGS: list[LayoutConfig] = [
    PatternStackLayout(),  # type: ignore[list-item]
]


def register_layout(config: LayoutConfig) -> None:
    """Register a new layout configuration."""
    LAYOUT_CONFIGS.append(config)


# =============================================================================
# Project Layout (Runtime Instance)
# =============================================================================


@dataclass
class ProjectLayout:
    """Runtime project layout with discovered paths and methods.

    This is the main interface for working with a project's structure.
    It's created by a LayoutConfig and provides methods for:
    - Discovering features and models
    - Importing models for database initialization
    - Validating project structure
    """

    # The config that created this layout
    config: LayoutConfig  # type: ignore[type-arg]

    # Discovered paths
    project_root: Path
    app_root: Path
    backend_root: Path
    frontend_root: Path
    features_dir: Path
    molecules_dir: Path
    organisms_dir: Path
    seeds_dir: Path

    # =========================================================================
    # Class Methods
    # =========================================================================

    @classmethod
    def detect(cls, project_root: Path | None = None) -> "ProjectLayout | None":
        """Auto-detect project layout from registered configurations.

        Tries each registered LayoutConfig in order and returns the first
        one that matches.

        Args:
            project_root: Project root directory (defaults to cwd)

        Returns:
            ProjectLayout if detected, None otherwise
        """
        if project_root is None:
            project_root = Path.cwd()

        project_root = project_root.resolve()

        for config in LAYOUT_CONFIGS:
            if config.matches(project_root):
                return config.build_layout(project_root)

        return None

    @classmethod
    def from_config(cls, project_root: Path, config_name: str) -> "ProjectLayout":
        """Create layout from a specific named configuration.

        Args:
            project_root: Project root directory
            config_name: Name of the layout config to use

        Returns:
            ProjectLayout instance

        Raises:
            ValueError: If config_name not found
        """
        for config in LAYOUT_CONFIGS:
            if config.name == config_name:
                return config.build_layout(project_root)

        available = [c.name for c in LAYOUT_CONFIGS]
        raise ValueError(f"Unknown layout config: {config_name}. Available: {available}")

    # =========================================================================
    # Feature Discovery
    # =========================================================================

    def discover_features(self) -> list[FeatureInfo]:
        """Discover all features in the features directory.

        Returns:
            List of FeatureInfo with metadata about each feature
        """
        if not self.features_dir.exists():
            return []

        features = []
        config = self.config

        for item in sorted(self.features_dir.iterdir()):
            if item.is_dir() and not item.name.startswith("_"):
                model_file = item / config.feature_model_file
                service_file = item / config.feature_service_file
                schemas_dir = item / config.feature_schemas_dir

                features.append(
                    FeatureInfo(
                        name=item.name,
                        path=item,
                        has_models=model_file.exists(),
                        has_service=service_file.exists(),
                        has_schemas=schemas_dir.is_dir(),
                        model_classes=self._find_model_classes(model_file)
                        if model_file.exists()
                        else [],
                    )
                )

        return features

    def _find_model_classes(self, model_file: Path) -> list[str]:
        """Find class names in a models.py file using AST parsing."""
        try:
            content = model_file.read_text()
            tree = ast.parse(content)

            classes = []
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Skip private classes and base classes
                    if not node.name.startswith("_"):
                        classes.append(node.name)

            return classes
        except (SyntaxError, OSError):
            return []

    # =========================================================================
    # Model Discovery and Import
    # =========================================================================

    def discover_models(self) -> list[ModelInfo]:
        """Discover all model classes across features.

        Returns:
            List of ModelInfo with metadata about each model
        """
        models = []

        for feature in self.discover_features():
            if feature.has_models:
                module_path = self._path_to_module(feature.path / self.config.feature_model_file)

                for class_name in feature.model_classes:
                    models.append(
                        ModelInfo(
                            name=class_name,
                            feature=feature.name,
                            module_path=module_path,
                            file_path=feature.path / self.config.feature_model_file,
                        )
                    )

        return models

    def import_all_models(self) -> int:
        """Import all model modules to register with Base.metadata.

        This must be called before Base.metadata.create_all() to ensure
        all tables are registered.

        Returns:
            Number of feature model modules imported
        """
        # Ensure project root is in sys.path
        project_root_str = str(self.project_root)
        if project_root_str not in sys.path:
            sys.path.insert(0, project_root_str)

        count = 0
        errors = []

        for feature in self.discover_features():
            if feature.has_models:
                module_path = self._path_to_module(feature.path / self.config.feature_model_file)

                try:
                    importlib.import_module(module_path)
                    count += 1
                except ImportError as e:
                    errors.append(f"{feature.name}: {e}")

        if errors:
            # Log warnings but don't fail
            import warnings

            for error in errors:
                warnings.warn(f"Failed to import model: {error}", stacklevel=2)

        return count

    def _path_to_module(self, file_path: Path) -> str:
        """Convert a file path to a Python module path.

        Example:
            app/backend/features/users/models.py -> app.backend.features.users.models
        """
        try:
            rel_path = file_path.relative_to(self.project_root)
        except ValueError:
            # Path is not relative to project root
            rel_path = file_path

        # Remove .py extension and convert to module path
        parts = list(rel_path.parts)
        if parts[-1].endswith(".py"):
            parts[-1] = parts[-1][:-3]

        return ".".join(parts)

    # =========================================================================
    # Validation
    # =========================================================================

    def validate_structure(self) -> "ValidationResult":
        """Validate project follows the expected structure.

        Returns:
            ValidationResult with errors and warnings
        """
        from pattern_stack.core.types import ValidationResult

        result = ValidationResult(is_valid=True)

        # Check required directories
        if not self.backend_root.exists():
            result.add_error(f"Missing backend directory: {self.backend_root}")

        if not self.features_dir.exists():
            result.add_error(f"Missing features directory: {self.features_dir}")

        # Validate features
        for feature in self.discover_features():
            if not feature.has_models:
                result.add_warning(
                    f"Feature '{feature.name}' missing {self.config.feature_model_file}"
                )
            if not feature.has_service:
                result.add_warning(
                    f"Feature '{feature.name}' missing {self.config.feature_service_file}"
                )

        # Check for main.py entry point
        main_py = self.backend_root / "main.py"
        if not main_py.exists():
            result.add_warning(f"Missing backend entry point: {main_py}")

        return result

    # =========================================================================
    # Utility
    # =========================================================================

    def __str__(self) -> str:
        """Human-readable representation."""
        return (
            f"ProjectLayout({self.config.name})\n"
            f"  project: {self.project_root}\n"
            f"  app:     {self.app_root}\n"
            f"  backend: {self.backend_root}\n"
            f"  features: {len(self.discover_features())} discovered"
        )


# =============================================================================
# Convenience Functions
# =============================================================================


def detect_layout(project_root: Path | None = None) -> ProjectLayout | None:
    """Auto-detect project layout.

    Convenience function that wraps ProjectLayout.detect().

    Args:
        project_root: Project root directory (defaults to cwd)

    Returns:
        ProjectLayout if detected, None otherwise
    """
    return ProjectLayout.detect(project_root)
