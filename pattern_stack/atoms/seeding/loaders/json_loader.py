"""JSON seed file loader.

Loads seed definitions from JSON files with the same structure as YAML:

```json
{
  "_meta": {
    "version": "1.0",
    "description": "Demo seed data"
  },
  "households": [
    {
      "seed_key": "demo-household",
      "display_name": "Demo Household"
    }
  ],
  "members": [
    {
      "seed_key": "alice",
      "household": "demo-household",
      "user_id": "d6fde044-...",
      "role": "admin"
    }
  ]
}
```
"""

import json
from pathlib import Path

from pattern_stack.atoms.seeding.loaders.yaml_loader import (
    _SPEC_REGISTRY,
)
from pattern_stack.atoms.seeding.spec import SeedPlan, SeedSpec, spec_from_dict


def load_json(path: Path) -> SeedPlan:
    """Load a JSON seed file into a SeedPlan.

    Args:
        path: Path to the JSON file

    Returns:
        SeedPlan with loaded specs

    Raises:
        ValueError: If entity type not registered or invalid format
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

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


def load_json_with_specs(path: Path, specs: dict[str, type[SeedSpec]]) -> SeedPlan:
    """Load a JSON file with explicit spec mapping.

    Args:
        path: Path to the JSON file
        specs: Mapping of entity_type -> SeedSpec class

    Returns:
        SeedPlan with loaded specs
    """
    # Temporarily register specs
    old_registry = dict(_SPEC_REGISTRY)
    _SPEC_REGISTRY.clear()
    _SPEC_REGISTRY.update(specs)

    try:
        return load_json(path)
    finally:
        # Restore original registry
        _SPEC_REGISTRY.clear()
        _SPEC_REGISTRY.update(old_registry)


def parse_json_string(content: str, specs: dict[str, type[SeedSpec]]) -> SeedPlan:
    """Parse JSON content from a string.

    Args:
        content: JSON content as string
        specs: Mapping of entity_type -> SeedSpec class

    Returns:
        SeedPlan with parsed specs
    """
    data = json.loads(content)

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
