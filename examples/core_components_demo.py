#!/usr/bin/env python3
"""Demo of Pattern Stack core components.

This example demonstrates how to use the AtomicLoader, DomainRegistry,
and ArchitectureValidator components.
"""

from pathlib import Path

from pattern_stack.core import (
    ArchitectureValidator,
    AtomicLoader,
    DomainConfig,
    DomainRegistry,
    LayerType,
)


def demo_atomic_loader():
    """Demonstrate the AtomicLoader component."""
    print("=== AtomicLoader Demo ===\n")
    
    # Create a loader for the current project
    loader = AtomicLoader(
        root_path=Path.cwd(),
        package_name="pattern_stack",
        auto_discover=True
    )
    
    # List all discovered components
    components = loader.list_components()
    
    for layer, names in components.items():
        if names:
            print(f"{layer.value}:")
            for name in names:
                print(f"  - {name}")
    
    # Check if specific components exist
    print(f"\nHas 'data' atom: {loader.has(LayerType.ATOMS, 'data')}")
    print(f"Has 'users' feature: {loader.has(LayerType.FEATURES, 'users')}")


def demo_domain_registry():
    """Demonstrate the DomainRegistry component."""
    print("\n=== DomainRegistry Demo ===\n")
    
    # Get the singleton registry
    registry = DomainRegistry()
    
    # Create a sample domain configuration
    auth_domain = DomainConfig(
        name="auth",
        version="1.0.0",
        description="Authentication domain",
        author="Pattern Stack Team",
        dependencies=[],
        atoms={"security": {}},
        features={"users": {}, "auth": {}}
    )
    
    # Register the domain
    registry.register_domain(auth_domain)
    
    # List registered domains
    print(f"Registered domains: {registry.list_domains()}")
    
    # Get domain info
    info = registry.get_domain_info("auth")
    print(f"\nAuth domain info:")
    print(f"  Version: {info['version']}")
    print(f"  Description: {info['description']}")
    
    # Clean up
    registry.clear()


def demo_architecture_validator():
    """Demonstrate the ArchitectureValidator component."""
    print("\n=== ArchitectureValidator Demo ===\n")
    
    # Create a validator
    validator = ArchitectureValidator()
    
    # Validate the entire project
    result = validator.validate_project(Path.cwd())
    
    print(f"Validation result: {result.get_summary()}")
    
    if result.warnings:
        print(f"\nWarnings ({len(result.warnings)}):")
        for warning in result.warnings[:5]:  # Show first 5
            print(f"  - {warning}")
    
    if result.errors:
        print(f"\nErrors ({len(result.errors)}):")
        for error in result.errors[:5]:  # Show first 5
            print(f"  - {error}")


def main():
    """Run all demos."""
    print("Pattern Stack Core Components Demo\n")
    
    demo_atomic_loader()
    demo_domain_registry()
    demo_architecture_validator()
    
    print("\nDemo complete!")


if __name__ == "__main__":
    main()