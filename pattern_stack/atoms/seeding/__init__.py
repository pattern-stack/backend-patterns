"""Pattern Stack Seeding Framework.

Provides declarative, idempotent data seeding that works through the API layer
to ensure all business logic, state transitions, and events are triggered.

Components:
- SeedRegistry: Tracks seeded entities for idempotency
- SeedContext: Execution context with service account and reference resolution
- SeedSpec: Base class for seed specifications
- Generator: Introspects Pattern models to generate SeedSpec classes
- Loaders: YAML, JSON, CSV parsers for seed files

Usage:
    from pattern_stack.atoms.seeding import SeedContext, SeedRegistry

    async with SeedContext(db) as ctx:
        await ctx.run_seed_file("seeds/demo.yaml")
"""

from pattern_stack.atoms.seeding.context import (
    SYSTEM_SERVICE_ACCOUNT,
    SeedContext,
    is_service_account,
)
from pattern_stack.atoms.seeding.registry import SeedRegistry
from pattern_stack.atoms.seeding.spec import SeedSpec

__all__ = [
    "SYSTEM_SERVICE_ACCOUNT",
    "SeedContext",
    "SeedRegistry",
    "SeedSpec",
    "is_service_account",
]
