"""YAML seed file loader.

Loads seed definitions from YAML files with this structure:

```yaml
# seeds/demo.yaml
_meta:
  version: "1.0"
  description: "Demo seed data"

households:
  - seed_key: demo-household
    display_name: "Demo Household"

members:
  - seed_key: alice
    household: demo-household  # Reference by seed_key
    user_id: "d6fde044-..."    # Literal UUID for external IDs
    role: admin

transactions:
  - seed_key: groceries-jan-5
    account: joint-checking
    amount: -125.50
    description: "Costco Weekly Shopping"
```

The loader:
1. Parses the YAML file
2. Looks up registered SeedSpec classes by entity type
3. Creates SeedSpec instances with type coercion
4. Returns a SeedPlan with specs in dependency order
"""

from pathlib import Path

import yaml

from pattern_stack.atoms.seeding.spec import SeedPlan, SeedSpec, spec_from_dict

# Registry of entity type -> SeedSpec class
# Apps register their specs here
_SPEC_REGISTRY: dict[str, type[SeedSpec]] = {}


def register_spec(entity_type: str, spec_class: type[SeedSpec]) -> None:
    """Register a SeedSpec class for an entity type.

    Called by apps to register their seed spec classes:

        from app.backend.seeds import HouseholdSeed
        register_spec("households", HouseholdSeed)

    Args:
        entity_type: The key used in YAML files (e.g., "households")
        spec_class: The SeedSpec subclass to instantiate
    """
    _SPEC_REGISTRY[entity_type] = spec_class


def get_registered_specs() -> dict[str, type[SeedSpec]]:
    """Get all registered spec classes.

    Returns:
        Dictionary of entity_type -> SeedSpec class
    """
    return dict(_SPEC_REGISTRY)


def load_yaml(path: Path) -> SeedPlan:
    """Load a YAML seed file into a SeedPlan.

    Args:
        path: Path to the YAML file

    Returns:
        SeedPlan with loaded specs

    Raises:
        ValueError: If entity type not registered or invalid format
    """
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise ValueError(f"Invalid seed file format: expected dict, got {type(data)}")

    plan = SeedPlan(source_file=str(path))

    # Process each entity type in order
    for entity_type, items in data.items():
        # Skip metadata section
        if entity_type.startswith("_"):
            continue

        if entity_type not in _SPEC_REGISTRY:
            raise ValueError(
                f"Unknown entity type: '{entity_type}'. "
                f"Registered types: {list(_SPEC_REGISTRY.keys())}. "
                "Register specs with register_spec() before loading."
            )

        spec_class = _SPEC_REGISTRY[entity_type]

        if not isinstance(items, list):
            raise ValueError(
                f"Entity type '{entity_type}' must be a list, got {type(items)}"
            )

        for item in items:
            if not isinstance(item, dict):
                raise ValueError(
                    f"Each item in '{entity_type}' must be a dict, got {type(item)}"
                )

            if "seed_key" not in item:
                raise ValueError(f"Missing 'seed_key' in {entity_type} item: {item}")

            spec = spec_from_dict(spec_class, item)
            plan.add(spec)

    return plan


def load_yaml_with_specs(path: Path, specs: dict[str, type[SeedSpec]]) -> SeedPlan:
    """Load a YAML file with explicit spec mapping.

    Alternative to global registry - pass specs directly:

        plan = load_yaml_with_specs("seeds/demo.yaml", {
            "households": HouseholdSeed,
            "members": MemberSeed,
        })

    Args:
        path: Path to the YAML file
        specs: Mapping of entity_type -> SeedSpec class

    Returns:
        SeedPlan with loaded specs
    """
    # Temporarily register specs
    old_registry = dict(_SPEC_REGISTRY)
    _SPEC_REGISTRY.clear()
    _SPEC_REGISTRY.update(specs)

    try:
        return load_yaml(path)
    finally:
        # Restore original registry
        _SPEC_REGISTRY.clear()
        _SPEC_REGISTRY.update(old_registry)


def parse_yaml_string(content: str, specs: dict[str, type[SeedSpec]]) -> SeedPlan:
    """Parse YAML content from a string.

    Useful for testing or programmatic seed generation.

    Args:
        content: YAML content as string
        specs: Mapping of entity_type -> SeedSpec class

    Returns:
        SeedPlan with parsed specs
    """
    data = yaml.safe_load(content)

    if not isinstance(data, dict):
        raise ValueError(f"Invalid seed format: expected dict, got {type(data)}")

    plan = SeedPlan()

    for entity_type, items in data.items():
        if entity_type.startswith("_"):
            continue

        if entity_type not in specs:
            raise ValueError(f"Unknown entity type: '{entity_type}'")

        spec_class = specs[entity_type]

        if not isinstance(items, list):
            continue

        for item in items:
            if isinstance(item, dict) and "seed_key" in item:
                spec = spec_from_dict(spec_class, item)
                plan.add(spec)

    return plan
