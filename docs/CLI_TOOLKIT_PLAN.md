# CLI Toolkit Refactor Blueprint

## Purpose
Build a reusable Pattern Stack CLI toolkit that downstream apps can import to
ship polished, guided command-line workflows with minimal boilerplate.

## Developer Experience North Star
- Declare a command via a single decorator or builder.
- Compose the flow by listing step functions; the toolkit handles routing,
  validation, styling, async execution, and context propagation.
- Reuse steps across commands and projects without touching presentation code.
- Test commands with scripted inputs using the same registry API.

## Layered Architecture (Pragmatic, Not Strict Atomic)
- **Primitives**: Async input components (`Prompt`, `Confirm`, `Select`,
  `MultiSelect`, `Secret`, validators, formatting helpers) with Rich styling.
- **Steps (Feature Layer)**: Domain-aware callables that collect a specific
  piece of intent. Contract: ``async def step(ctx: CLIContext) -> StepResult``
  plus optional metadata (`@step(name=..., depends_on=[...])`).
- **Flows**: Generic orchestrators (`Flow`, `Wizard`, `Menu`, `Pipeline`) that
  run steps in order, manage progress/backtracking, and maintain shared context.
- **Commands (Organisms)**: Declarative definitions that tie flows to command
  names, execute side effects, and surface results/errors consistently.
- **Registry/Core**: Command router, plugin loading, configuration discovery,
  global state, logging, error handling, test harness.

## Directory Sketch
```
cli/
  __init__.py
  main.py               # Entry point: imports registry and runs cli.run()
  shared.py             # Optional shared steps/utilities
  features/
    services/
      __init__.py
      steps.py          # Domain-specific step functions
      commands.py       # Flow + command definitions
```

## Minimal DX Example (target API)
```python
# cli/features/services/steps.py
from pattern_cli import step, inputs

@step(name="choose_profile")
async def choose_profile(ctx):
    profile = await inputs.select(
        prompt="Select service profile",
        choices=[("core", "Core services"), ("ui", "Core + UI")]
    )
    return {"profile": profile}

@step(name="confirm", depends_on=["choose_profile"])
async def confirm(ctx):
    profile = ctx["choose_profile"]["profile"]
    proceed = await inputs.confirm(
        f"Start services with profile '{profile}'?"
    )
    return {"confirmed": proceed}
```
```python
# cli/features/services/commands.py
from pattern_cli import command, Flow
from .steps import choose_profile, confirm
from pattern_stack.atoms.services import ServiceManager

@command("services:start", description="Start Pattern Stack services")
async def start_services(ctx):
    flow = Flow(steps=[choose_profile, confirm])
    results = await flow.run(ctx)
    if not results["confirm"]["confirmed"]:
        return "Cancelled."
    ServiceManager().start(profile=results["choose_profile"]["profile"])
    return "Services started."
```
```python
# cli/main.py
from pattern_cli import Registry
from cli.features.services.commands import start_services

registry = Registry()
registry.register(start_services)

if __name__ == "__main__":
    registry.run()
```

## Toolkit Responsibilities
- Async-safe, styled input primitives.
- Validation helpers and retry loops (`@validate`, schema support).
- Context container passed to steps and flows, with checkpoint/rollback hooks.
- Progress reporting, breadcrumbs, and consistent success/failure messaging.
- Exception handling and logging tied to Pattern Stack conventions.
- Test harness (`registry.test("cmd", scripted_inputs=[...])`).

## Adoption Plan
1. Implement core primitives and registry in a new `pattern_cli` package.
2. Port one existing command (`services status`) as a proof of concept.
3. Add scripted tests to lock in the DX and prevent regressions.
4. Incrementally migrate remaining commands, deprecate legacy parser once
   parity is reached.

## Open Questions / Next Decisions
- Final decorator API surface (`@command`/`@step` names, metadata options).
- How much of Rich/prompt_toolkit to expose vs. hide behind our primitives.
- Whether flows should support branching/backtracking out of the box or via
  optional mixins.
- Packaging strategy for distributing the toolkit (`pattern-cli` vs bundling
  inside Pattern Stack package).
