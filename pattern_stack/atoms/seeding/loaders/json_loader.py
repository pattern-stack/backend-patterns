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

from pathlib import Path

from pattern_stack.atoms.seeding.loaders._errors import parse_json
from pattern_stack.atoms.seeding.loaders.yaml_loader import (
    _SPEC_REGISTRY,
    _process_entities,
)
from pattern_stack.atoms.seeding.spec import SeedPlan, SeedSpec


def load_json(path: Path) -> SeedPlan:
    """Load a JSON seed file into a SeedPlan.

    Args:
        path: Path to the JSON file

    Returns:
        SeedPlan with loaded specs

    Raises:
        SeedFileError: If entity type not registered or invalid format
    """
    with open(path, encoding="utf-8") as f:
        data = parse_json(f.read(), source=path)

    plan = SeedPlan(source_file=str(path))
    _process_entities(data, _SPEC_REGISTRY, plan, source=path)
    return plan


def load_json_with_specs(path: Path, specs: dict[str, type[SeedSpec]]) -> SeedPlan:
    """Load a JSON file with explicit spec mapping.

    Args:
        path: Path to the JSON file
        specs: Mapping of entity_type -> SeedSpec class

    Returns:
        SeedPlan with loaded specs
    """
    with open(path, encoding="utf-8") as f:
        data = parse_json(f.read(), source=path)

    plan = SeedPlan(source_file=str(path))
    _process_entities(data, specs, plan, source=path)
    return plan


def parse_json_string(content: str, specs: dict[str, type[SeedSpec]]) -> SeedPlan:
    """Parse JSON content from a string.

    Args:
        content: JSON content as string
        specs: Mapping of entity_type -> SeedSpec class

    Returns:
        SeedPlan with parsed specs
    """
    data = parse_json(content)
    plan = SeedPlan()
    _process_entities(data, specs, plan)
    return plan
