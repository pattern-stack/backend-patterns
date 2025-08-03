"""Domain registry for Pattern Stack framework.

This module manages domain plugins and extensions, allowing for modular
architecture components to be registered and validated.
"""

import json
from pathlib import Path
from typing import Any, ClassVar

import yaml

from pattern_stack.core.exceptions import (
    DomainConflictError,
    RegistryError,
    ValidationError,
)
from pattern_stack.core.loader import AtomicLoader
from pattern_stack.core.types import DomainConfig, LayerType


class DomainRegistry:
    """Manages domain plugins and extensions.

    The registry tracks all registered domains, validates their structure,
    and manages dependencies between domains.
    """

    _instance: ClassVar["DomainRegistry | None"] = None

    def __new__(cls) -> "DomainRegistry":
        """Ensure singleton pattern for the registry."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        """Initialize the domain registry."""
        if not hasattr(self, "_initialized"):
            self._domains: dict[str, DomainConfig] = {}
            self._loaders: dict[str, AtomicLoader] = {}
            self._initialized = True

    def register_domain(
        self,
        config: DomainConfig,
        domain_path: Path | None = None,
        validate: bool = True,
    ) -> None:
        """Register a domain with the registry.

        Args:
            config: Domain configuration
            domain_path: Optional path to domain directory
            validate: Whether to validate the domain structure

        Raises:
            DomainConflictError: If domain name already exists
            ValidationError: If domain validation fails
        """
        if config.name in self._domains:
            raise DomainConflictError(
                config.name,
                "registration",
                f"Domain '{config.name}' is already registered",
            )

        if validate and domain_path:
            self._validate_domain_structure(config, domain_path)

        # Check dependencies
        if validate:
            for dep in config.dependencies:
                if dep not in self._domains:
                    raise RegistryError(
                        f"Domain '{config.name}' depends on unregistered domain '{dep}'",
                        domain=config.name,
                    )

        self._domains[config.name] = config

        # Create loader for the domain if path provided
        if domain_path:
            loader = AtomicLoader(
                root_path=domain_path,
                package_name=config.name,
                auto_discover=True,
            )
            self._loaders[config.name] = loader

    def unregister_domain(self, name: str) -> None:
        """Unregister a domain from the registry.

        Args:
            name: Name of the domain to unregister

        Raises:
            RegistryError: If domain is not registered or has dependents
        """
        if name not in self._domains:
            raise RegistryError(f"Domain '{name}' is not registered", domain=name)

        # Check if other domains depend on this one
        dependents = [
            d.name
            for d in self._domains.values()
            if name in d.dependencies
        ]
        if dependents:
            raise RegistryError(
                f"Cannot unregister domain '{name}' - "
                f"the following domains depend on it: {', '.join(dependents)}",
                domain=name,
            )

        del self._domains[name]
        if name in self._loaders:
            del self._loaders[name]

    def get_domain(self, name: str) -> DomainConfig:
        """Get configuration for a registered domain.

        Args:
            name: Name of the domain

        Returns:
            Domain configuration

        Raises:
            RegistryError: If domain is not registered
        """
        if name not in self._domains:
            raise RegistryError(f"Domain '{name}' is not registered", domain=name)
        return self._domains[name]

    def list_domains(self) -> list[str]:
        """List all registered domain names.

        Returns:
            List of domain names
        """
        return list(self._domains.keys())

    def get_domain_loader(self, name: str) -> AtomicLoader | None:
        """Get the loader for a domain.

        Args:
            name: Name of the domain

        Returns:
            AtomicLoader instance or None if no loader registered
        """
        return self._loaders.get(name)

    def validate_domain_structure(self, name: str) -> None:
        """Validate the structure of a registered domain.

        Args:
            name: Name of the domain to validate

        Raises:
            RegistryError: If domain is not registered
            ValidationError: If validation fails
        """
        if name not in self._domains:
            raise RegistryError(f"Domain '{name}' is not registered", domain=name)

        config = self._domains[name]
        loader = self._loaders.get(name)

        if not loader:
            raise RegistryError(
                f"No loader registered for domain '{name}'", domain=name
            )

        # Validate that declared components exist
        for layer in LayerType:
            declared = getattr(config, layer.value, {})
            if declared:
                discovered = loader.list_components(layer)
                for component_name in declared:
                    if component_name not in discovered[layer]:
                        raise ValidationError(
                            f"Domain '{name}' declares {layer.value} "
                            f"'{component_name}' but it was not found"
                        )

    def load_domain_config(self, config_path: Path) -> DomainConfig:
        """Load domain configuration from a file.

        Args:
            config_path: Path to configuration file (YAML or JSON)

        Returns:
            Loaded domain configuration

        Raises:
            RegistryError: If file cannot be loaded
            ValidationError: If configuration is invalid
        """
        if not config_path.exists():
            raise RegistryError(f"Configuration file not found: {config_path}")

        try:
            with open(config_path) as f:
                if config_path.suffix in [".yaml", ".yml"]:
                    data = yaml.safe_load(f)
                elif config_path.suffix == ".json":
                    data = json.load(f)
                else:
                    raise RegistryError(
                        f"Unsupported configuration format: {config_path.suffix}"
                    )
        except Exception as e:
            raise RegistryError(
                f"Failed to load configuration from {config_path}: {e}"
            ) from e

        try:
            return DomainConfig(**data)
        except Exception as e:
            raise ValidationError(
                f"Invalid domain configuration in {config_path}: {e}"
            ) from e

    def resolve_dependencies(self, name: str) -> list[str]:
        """Resolve all dependencies for a domain.

        Args:
            name: Name of the domain

        Returns:
            List of domain names in dependency order

        Raises:
            RegistryError: If domain is not registered or circular dependency exists
        """
        if name not in self._domains:
            raise RegistryError(f"Domain '{name}' is not registered", domain=name)

        resolved: list[str] = []
        visited: set[str] = set()

        def _resolve(domain_name: str, path: list[str]) -> None:
            if domain_name in path:
                cycle = " -> ".join([*path, domain_name])
                raise RegistryError(
                    f"Circular dependency detected: {cycle}",
                    domain=domain_name,
                )

            if domain_name in visited:
                return

            visited.add(domain_name)
            domain = self._domains[domain_name]

            for dep in domain.dependencies:
                if dep not in self._domains:
                    raise RegistryError(
                        f"Domain '{domain_name}' depends on "
                        f"unregistered domain '{dep}'",
                        domain=domain_name,
                    )
                _resolve(dep, [*path, domain_name])

            if domain_name not in resolved:
                resolved.append(domain_name)

        _resolve(name, [])
        return resolved

    def get_domain_info(self, name: str) -> dict[str, Any]:
        """Get detailed information about a domain.

        Args:
            name: Name of the domain

        Returns:
            Dictionary with domain information

        Raises:
            RegistryError: If domain is not registered
        """
        config = self.get_domain(name)
        loader = self.get_domain_loader(name)

        info = {
            "name": config.name,
            "version": config.version,
            "description": config.description,
            "author": config.author,
            "dependencies": config.dependencies,
            "components": {},
        }

        if loader:
            components = loader.list_components()
            info["components"] = {
                layer.value: names
                for layer, names in components.items()
            }

        return info

    def _validate_domain_structure(
        self, config: DomainConfig, domain_path: Path
    ) -> None:
        """Validate domain directory structure.

        Args:
            config: Domain configuration
            domain_path: Path to domain directory

        Raises:
            ValidationError: If structure is invalid
        """
        if not domain_path.exists():
            raise ValidationError(f"Domain path does not exist: {domain_path}")

        if not domain_path.is_dir():
            raise ValidationError(f"Domain path is not a directory: {domain_path}")

        # Check for at least one layer directory
        has_layer = False
        for layer in LayerType:
            layer_path = domain_path / layer.value
            if layer_path.exists() and layer_path.is_dir():
                has_layer = True
                break

        if not has_layer:
            raise ValidationError(
                f"Domain '{config.name}' has no layer directories "
                f"(atoms, features, molecules, organisms)"
            )

    def clear(self) -> None:
        """Clear all registered domains.

        This is mainly useful for testing.
        """
        self._domains.clear()
        self._loaders.clear()
