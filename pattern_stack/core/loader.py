"""Atomic component loader for Pattern Stack framework.

This module provides automatic discovery and loading of atomic architecture
components within a Pattern Stack application.
"""

import importlib
import importlib.util
import sys
from pathlib import Path
from typing import Any, TypeVar

from pattern_stack.core.exceptions import ComponentNotFoundError, LoaderError
from pattern_stack.core.types import ComponentMetadata, LayerType

T = TypeVar("T")


class AtomicLoader:
    """Auto-discovers and loads atomic architecture components.

    The loader scans the project structure to find and register components
    from each layer of the atomic architecture.
    """

    def __init__(
        self,
        root_path: Path | None = None,
        package_name: str = "pattern_stack",
        auto_discover: bool = True,
    ) -> None:
        """Initialize the atomic loader.

        Args:
            root_path: Root path to search for components (defaults to cwd)
            package_name: Base package name for the application
            auto_discover: Whether to automatically discover components on init
        """
        self.root_path = root_path or Path.cwd()
        self.package_name = package_name
        self._components: dict[LayerType, dict[str, ComponentMetadata]] = {
            layer: {} for layer in LayerType
        }
        self._loaded_modules: dict[str, Any] = {}

        if auto_discover:
            self.discover_all()

    def discover_all(self) -> None:
        """Discover all components in all layers."""
        for layer in LayerType:
            self.discover_layer(layer)

    def discover_layer(self, layer: LayerType) -> dict[str, ComponentMetadata]:
        """Discover all components in a specific layer.

        Args:
            layer: The layer to discover components in

        Returns:
            Dictionary of discovered components
        """
        layer_path = self.root_path / self.package_name / layer.value
        if not layer_path.exists():
            return {}

        discovered = {}
        for item in layer_path.iterdir():
            if item.is_dir() and not item.name.startswith("_"):
                # It's a sub-package
                component = self._discover_package(item, layer)
                if component:
                    discovered[component.name] = component
                    self._components[layer][component.name] = component
            elif (
                item.is_file()
                and item.suffix == ".py"
                and not item.name.startswith("_")
            ):
                # It's a module
                component = self._discover_module(item, layer)
                if component:
                    discovered[component.name] = component
                    self._components[layer][component.name] = component

        return discovered

    def discover_atoms(self) -> dict[str, ComponentMetadata]:
        """Discover all atom components.

        Returns:
            Dictionary of discovered atom components
        """
        return self.discover_layer(LayerType.ATOMS)

    def discover_features(self) -> dict[str, ComponentMetadata]:
        """Discover all feature components.

        Returns:
            Dictionary of discovered feature components
        """
        return self.discover_layer(LayerType.FEATURES)

    def discover_molecules(self) -> dict[str, ComponentMetadata]:
        """Discover all molecule components.

        Returns:
            Dictionary of discovered molecule components
        """
        return self.discover_layer(LayerType.MOLECULES)

    def discover_organisms(self) -> dict[str, ComponentMetadata]:
        """Discover all organism components.

        Returns:
            Dictionary of discovered organism components
        """
        return self.discover_layer(LayerType.ORGANISMS)

    def get_component(self, layer: LayerType, name: str) -> ComponentMetadata:
        """Get metadata for a specific component.

        Args:
            layer: The layer the component is in
            name: Name of the component

        Returns:
            Component metadata

        Raises:
            ComponentNotFoundError: If component is not found
        """
        if name not in self._components[layer]:
            raise ComponentNotFoundError(name, layer.value)
        return self._components[layer][name]

    def load_component(self, layer: LayerType, name: str) -> Any:
        """Load a specific component module.

        Args:
            layer: The layer the component is in
            name: Name of the component

        Returns:
            The loaded module

        Raises:
            ComponentNotFoundError: If component is not found
            LoaderError: If component cannot be loaded
        """
        component = self.get_component(layer, name)

        if component.module_path in self._loaded_modules:
            return self._loaded_modules[component.module_path]

        try:
            # For plugin components, use spec-based loading for security
            if "." in name and component.file_path:
                spec = importlib.util.spec_from_file_location(
                    component.module_path, component.file_path
                )
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    sys.modules[component.module_path] = module
                    spec.loader.exec_module(module)
                    self._loaded_modules[component.module_path] = module
                    return module
            
            # Standard import for regular components
            module = importlib.import_module(component.module_path)
            self._loaded_modules[component.module_path] = module
            return module
        except ImportError as e:
            raise LoaderError(
                f"Failed to import component '{name}'",
                module_path=component.module_path,
            ) from e

    def register_plugin(self, plugin_path: Path, domain_name: str) -> None:
        """Register a domain plugin with the loader.

        Args:
            plugin_path: Path to the plugin directory
            domain_name: Name of the domain

        Raises:
            LoaderError: If plugin registration fails
        """
        if not plugin_path.exists():
            raise LoaderError(f"Plugin path does not exist: {plugin_path}")

        # Discover components in the plugin
        for layer in LayerType:
            layer_path = plugin_path / layer.value
            if layer_path.exists():
                for item in layer_path.iterdir():
                    if item.is_dir() and not item.name.startswith("_"):
                        component = self._discover_package(
                            item, layer, domain_prefix=domain_name
                        )
                        if component:
                            # Add with domain prefix to avoid conflicts
                            full_name = f"{domain_name}.{component.name}"
                            self._components[layer][full_name] = component

    def list_components(
        self, layer: LayerType | None = None
    ) -> dict[LayerType, list[str]]:
        """List all discovered components.

        Args:
            layer: Optional layer to filter by

        Returns:
            Dictionary mapping layers to component names
        """
        if layer:
            return {layer: list(self._components[layer].keys())}

        return {layer: list(self._components[layer].keys()) for layer in LayerType}

    def _discover_package(
        self,
        package_path: Path,
        layer: LayerType,
        domain_prefix: str = "",
    ) -> ComponentMetadata | None:
        """Discover a package component.

        Args:
            package_path: Path to the package
            layer: Layer the package is in
            domain_prefix: Optional domain prefix for plugins

        Returns:
            Component metadata or None
        """
        init_file = package_path / "__init__.py"
        if not init_file.exists():
            return None

        name = package_path.name
        relative_path = package_path.relative_to(self.root_path)
        module_path = str(relative_path).replace("/", ".")

        if domain_prefix:
            module_path = f"{domain_prefix}.{module_path}"

        # Try to extract metadata from __init__.py
        metadata = self._extract_metadata(init_file)

        return ComponentMetadata(
            name=name,
            layer=layer,
            module_path=module_path,
            file_path=package_path,
            description=metadata.get("description", ""),
            version=metadata.get("version", "0.1.0"),
            dependencies=metadata.get("dependencies", []),
            author=metadata.get("author", ""),
            exports=metadata.get("__all__", []),
        )

    def _discover_module(
        self,
        module_path: Path,
        layer: LayerType,
        domain_prefix: str = "",
    ) -> ComponentMetadata | None:
        """Discover a module component.

        Args:
            module_path: Path to the module
            layer: Layer the module is in
            domain_prefix: Optional domain prefix for plugins

        Returns:
            Component metadata or None
        """
        name = module_path.stem
        relative_path = module_path.relative_to(self.root_path)
        module_path_str = str(relative_path.with_suffix("")).replace("/", ".")

        if domain_prefix:
            module_path_str = f"{domain_prefix}.{module_path_str}"

        # Try to extract metadata from the module
        metadata = self._extract_metadata(module_path)

        return ComponentMetadata(
            name=name,
            layer=layer,
            module_path=module_path_str,
            file_path=module_path,
            description=metadata.get("description", ""),
            version=metadata.get("version", "0.1.0"),
            dependencies=metadata.get("dependencies", []),
            author=metadata.get("author", ""),
            exports=metadata.get("__all__", []),
        )

    def _extract_metadata(self, file_path: Path) -> dict[str, Any]:
        """Extract metadata from a Python file.

        Args:
            file_path: Path to the Python file

        Returns:
            Dictionary of extracted metadata
        """
        metadata: dict[str, Any] = {}

        try:
            # Read the file and look for metadata
            with open(file_path, encoding='utf-8') as f:
                content = f.read()

            # Simple extraction of docstring
            import ast

            tree = ast.parse(content)
            docstring = ast.get_docstring(tree)
            if docstring:
                metadata["description"] = docstring.split("\n")[0]

            # Look for __all__
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id == "__all__":
                            if isinstance(node.value, ast.List):
                                exports = []
                                for elt in node.value.elts:
                                    if isinstance(elt, ast.Constant):
                                        exports.append(elt.value)
                                metadata["__all__"] = exports
                            break

        except Exception:
            # If we can't parse the file, just return empty metadata
            pass

        return metadata

    def has(self, layer: LayerType, name: str) -> bool:
        """Check if a component exists.

        Args:
            layer: Layer to check in
            name: Component name

        Returns:
            True if component exists
        """
        return name in self._components[layer]

    def require(self, layer: LayerType, *names: str) -> None:
        """Require that components exist, raising error if not.

        Args:
            layer: Layer to check in
            *names: Component names to require

        Raises:
            ComponentNotFoundError: If any component is not found
        """
        missing = [name for name in names if not self.has(layer, name)]
        if missing:
            raise ComponentNotFoundError(
                f"Required {layer.value} not found: {', '.join(missing)}",
                layer.value,
            )
