# Architecture Comparison: pts vs sdbt

This document compares the current pts CLI architecture with the sdbt (SpotHero dbt CLI) architecture to inform refactoring decisions.

## Executive Summary

| Aspect | pts (current) | sdbt | Gap |
|--------|--------------|------|-----|
| **CLI layer** | Mixed with logic (2600 lines) | Thin, delegates (250 lines) | 🔴 Critical |
| **Service layer** | None | Yes | 🔴 Critical |
| **Workflows** | None | Yes | 🔴 Critical |
| **Domain models** | Scattered | Clean `/domain/` | 🟠 High |
| **Largest file** | cli.py @ 2622 lines | setup_workflow.py @ 786 lines | 🔴 Critical |
| **Test coverage** | 78% (after expansion) | ~85% | 🟢 Good |

---

## sdbt Architecture (Reference)

```
dbt_cli/  (~8,100 lines total)
├── cli/                     # CLI layer (THIN - delegates immediately)
│   ├── main.py       250    # Entry point, routing only
│   ├── commands.py          # Command handlers → call workflows
│   ├── prompts.py           # User interaction
│   └── ui/                  # Rich components
│       ├── progress.py
│       ├── panels.py
│       └── tables.py
│
├── domain/                  # Pure data models (Pydantic)
│   ├── project.py    164    # Project entity
│   ├── user.py        76    # User entity
│   ├── workspace.py  104    # Config root
│   ├── database.py   146    # DB config
│   ├── proxy.py      124    # Proxy config
│   └── validation.py 109    # Result types
│
├── services/                # Business logic (single-responsibility)
│   ├── project_service.py      530   # Discovery, CRUD, dbt commands
│   ├── profile_service.py      370   # Profile generation
│   ├── environment_service.py  228   # Venv, dependencies
│   └── user_service.py         117   # User config
│
├── workflows/               # Orchestration (coordinates services)
│   ├── setup_workflow.py       786   # Multi-service setup
│   └── verification_workflow.py 258  # Multi-service verify
│
└── utils/                   # Utilities
    ├── config_loader.py
    └── yaml_utils.py
```

### sdbt Layer Responsibilities

| Layer | Responsibility | Can Import |
|-------|---------------|------------|
| **cli/** | Parse args, render output | workflows, ui |
| **workflows/** | Orchestrate multi-service ops | services, domain |
| **services/** | Single-responsibility business logic | domain, utils |
| **domain/** | Pure data models | nothing |

**Critical Rule**: Services cannot import each other. Workflows coordinate cross-service operations.

---

## pts Architecture (Current)

```
pts/  (~15,000+ lines)
├── domains/              # 🔴 CLI + Logic MIXED
│   ├── deploy/
│   │   ├── cli.py           2622 lines  ← CLI + orchestration mixed
│   │   ├── generator.py     2257 lines  ← Pure logic (good)
│   │   ├── platforms/gcp.py 1307 lines  ← Provider (good structure)
│   │   ├── config.py         714 lines  ← Config parsing (good)
│   │   ├── images.py         431 lines  ← Logic (should be service)
│   │   ├── state.py          360 lines  ← Logic (should be service)
│   │   ├── health.py         250 lines  ← Logic (should be service)
│   │   ├── local.py          474 lines  ← Logic (should be service)
│   │   └── dockerfiles.py    200 lines  ← Logic (should be service)
│   ├── db.py                  833 lines  ← CLI + logic mixed
│   ├── github.py              582 lines  ← CLI + logic mixed
│   ├── dev.py                 400 lines  ← CLI + logic mixed
│   └── services.py            350 lines  ← CLI + logic mixed
│
├── primitives/           # Low-level utilities (partial)
│   ├── docker.py         # Docker compose wrapper
│   ├── apps.py           # Process management
│   ├── gh.py             # GitHub CLI wrapper
│   └── ...
│
├── ui/                   # Output (good)
├── config.py             # Project config
└── registry.py           # Port registry
```

### pts Problems

1. **No service layer** - Business logic lives in CLI handlers
2. **`domains/` does double duty** - Commands AND orchestration mixed
3. **Untestable orchestration** - Can't test business logic without mocking CLI
4. **deploy/cli.py is 2600 lines** - Doing too much
5. **No workflow coordination** - Complex flows buried in CLI functions

---

## Side-by-Side: Setup Flow Comparison

### sdbt Setup Flow (Clean)

```python
# cli/commands.py - THIN
@app.command()
def setup():
    """Set up dbt projects."""
    workflow = SetupWorkflow()
    result = workflow.run()
    ui.display_result(result)

# workflows/setup_workflow.py - ORCHESTRATION
class SetupWorkflow:
    def __init__(self):
        self.project_service = ProjectService()
        self.profile_service = ProfileService()
        self.env_service = EnvironmentService()

    def run(self) -> SetupResult:
        projects = self.project_service.discover()
        for project in projects:
            self.env_service.setup_venv(project)
            self.profile_service.generate(project)
        return SetupResult(projects=projects)

# services/project_service.py - SINGLE RESPONSIBILITY
class ProjectService:
    def discover(self) -> list[Project]:
        """Find dbt projects in workspace."""
        # Pure business logic, no CLI concerns
```

### pts Setup Flow (Current - Mixed)

```python
# domains/deploy/cli.py - EVERYTHING MIXED
@deploy.command()
def setup(ctx: typer.Context):
    """Set up deployment configuration."""
    config = ctx.obj

    # 350+ lines of:
    # - User prompts (questionary)
    # - GCP authentication
    # - Project validation
    # - Config file writing
    # - API enablement
    # - Terraform initialization
    # - Output formatting
    # ALL IN ONE FUNCTION
```

---

## Key Differences

### 1. CLI Thickness

| Metric | sdbt | pts |
|--------|------|-----|
| CLI entry point | ~250 lines | ~2600 lines |
| Logic in CLI | 0% | ~80% |
| Commands per file | 5-10 | 20+ |

### 2. Service Isolation

**sdbt**: Each service has single responsibility
```
project_service.py   → Project CRUD only
profile_service.py   → Profile generation only
environment_service.py → Venv management only
```

**pts**: No services, logic scattered
```
cli.py → Everything for deploy
db.py  → Everything for database
dev.py → Everything for dev environment
```

### 3. Cross-Cutting Concerns

**sdbt**: Workflows coordinate services
```python
class SetupWorkflow:
    # Coordinates project + profile + environment services
```

**pts**: CLI functions coordinate directly
```python
def cmd_setup():
    # Does everything inline, 350+ lines
```

### 4. Testability

**sdbt**: Services easily unit tested
```python
def test_project_discovery():
    service = ProjectService()
    projects = service.discover("/path")
    assert len(projects) == 2
```

**pts**: Must mock CLI to test logic
```python
def test_setup():
    # Need to mock typer.Context, questionary, subprocess...
    # 50+ lines of mocking for simple logic test
```

---

## Complexity Comparison

### pts deploy/cli.py Function Analysis

| Function | Lines | Responsibility | Should Be |
|----------|-------|----------------|-----------|
| `cmd_setup` | 349 | Setup wizard | `SetupWorkflow` |
| `cmd_plan` | 98 | Terraform plan | `TerraformService.plan()` |
| `cmd_apply` | 127 | Terraform apply | `TerraformService.apply()` |
| `cmd_destroy` | 89 | Terraform destroy | `TerraformService.destroy()` |
| `cmd_status` | 156 | Show status | `StatusService.get()` |
| `cmd_logs` | 67 | Show logs | `LogService.stream()` |
| `cmd_seed` | 234 | Seed database | `SeedWorkflow` |
| `run_terraform` | 89 | Execute TF | `TerraformService._run()` |
| `preflight_check` | 76 | Check APIs | `PlatformProvider.preflight()` |
| `_handle_stale_lock` | 45 | Lock handling | `StateService.handle_lock()` |

**Total extractable**: ~1,330 lines (50% of file)

---

## Proposed pts Architecture

```
pts/
├── cli/                          # THIN CLI layer
│   ├── __init__.py               # App init, common options
│   ├── main.py                   # Entry point, top-level routing
│   ├── deploy.py                 # Deploy commands → deploy.workflows
│   ├── dev.py                    # Dev commands → dev.services
│   ├── db.py                     # DB commands → db.services
│   ├── services.py               # Docker commands → docker provider
│   └── github.py                 # GitHub commands → github provider
│
├── domains/                      # ISOLATED domain packages
│   ├── deploy/
│   │   ├── models.py             # DeployConfig, Platform, etc.
│   │   ├── services/             # Deploy-specific services
│   │   │   ├── terraform.py      # Terraform operations
│   │   │   ├── generator.py      # TF file generation
│   │   │   ├── state.py          # State management
│   │   │   ├── health.py         # Health checks
│   │   │   └── images.py         # Image building
│   │   ├── workflows/            # Multi-service orchestration
│   │   │   ├── deploy_workflow.py
│   │   │   └── setup_workflow.py
│   │   └── providers/            # Deploy-specific provider adapters
│   │       ├── base.py           # PlatformProvider protocol
│   │       ├── gcp.py            # GCP adapter
│   │       └── proxmox.py        # Proxmox adapter
│   │
│   ├── dev/
│   │   ├── models.py
│   │   ├── services/
│   │   │   └── environment.py
│   │   └── workflows/
│   │       └── dev_workflow.py
│   │
│   └── db/
│       ├── models.py
│       └── services/
│           ├── migration.py
│           └── seeding.py
│
├── core/                         # SHARED infrastructure
│   ├── providers/                # External system integrations
│   │   ├── gcp/
│   │   │   ├── auth.py           # Authentication (reusable)
│   │   │   ├── apis.py           # API enablement
│   │   │   └── secrets.py        # Secret Manager
│   │   ├── docker/
│   │   │   ├── compose.py        # Docker Compose wrapper
│   │   │   └── registry.py       # Registry operations
│   │   └── github/
│   │       └── gh.py             # GitHub CLI wrapper
│   │
│   ├── config/                   # Global configuration
│   │   ├── project.py            # ProjectConfig
│   │   ├── registry.py           # Port registry
│   │   └── ports.py              # Port allocation
│   │
│   └── primitives/               # Low-level utilities
│       ├── process.py
│       ├── shell.py
│       └── apps.py
│
├── ui/                           # Output formatting
│   ├── output.py
│   ├── themes.py
│   ├── icons.py
│   └── tokens.py
│
└── models/                       # Shared base models
    ├── base.py
    └── errors.py
```

---

## Layer Rules (Proposed)

```
┌─────────────────────────────────────────────────────────────┐
│  cli/                                                        │
│  - Parse arguments                                           │
│  - Call workflows/services                                   │
│  - Format output via ui/                                     │
│  - NO business logic                                         │
├─────────────────────────────────────────────────────────────┤
│  domains/{domain}/workflows/                                 │
│  - Coordinate multiple services                              │
│  - Handle complex multi-step flows                           │
│  - Transaction boundaries                                    │
├─────────────────────────────────────────────────────────────┤
│  domains/{domain}/services/                                  │
│  - Single responsibility                                     │
│  - Pure business logic                                       │
│  - Use providers for external calls                          │
│  - CANNOT import other services                              │
├─────────────────────────────────────────────────────────────┤
│  domains/{domain}/providers/                                 │
│  - Adapt core/providers for domain use                       │
│  - Implement domain-specific protocols                       │
├─────────────────────────────────────────────────────────────┤
│  core/providers/                                             │
│  - Reusable external integrations                            │
│  - Stateless                                                 │
│  - Shared across domains                                     │
├─────────────────────────────────────────────────────────────┤
│  core/primitives/                                            │
│  - Low-level utilities                                       │
│  - No domain knowledge                                       │
└─────────────────────────────────────────────────────────────┘
```

### Import Rules

| Layer | Can Import |
|-------|------------|
| `cli/` | `domains/*/workflows/`, `domains/*/services/`, `ui/` |
| `workflows/` | `services/`, `providers/`, `models/` |
| `services/` | `providers/`, `models/`, `core/primitives/` |
| `providers/` | `core/providers/`, `core/primitives/` |
| `core/providers/` | `core/primitives/` |
| `core/primitives/` | stdlib only |

---

## Migration Strategy

### Phase 1: Extract Services (Low Risk)

Files already well-tested, safe to move:
- `generator.py` → `domains/deploy/services/generator.py` (99% coverage)
- `health.py` → `domains/deploy/services/health.py` (100% coverage)
- `state.py` → `domains/deploy/services/state.py` (99% coverage)
- `images.py` → `domains/deploy/services/images.py` (87% coverage)

### Phase 2: Create Workflows

Extract from cli.py:
- `cmd_setup` → `domains/deploy/workflows/setup_workflow.py`
- `cmd_seed` → `domains/deploy/workflows/seed_workflow.py`
- Plan/apply/destroy → `domains/deploy/workflows/deploy_workflow.py`

### Phase 3: Thin the CLI

Reduce cli.py to:
- Argument parsing
- Workflow instantiation
- Output formatting

### Phase 4: Extract Core Providers

Move reusable code:
- GCP auth → `core/providers/gcp/auth.py`
- Docker compose → `core/providers/docker/compose.py`
- GitHub CLI → `core/providers/github/gh.py`

---

## Benefits of Refactoring

| Benefit | Impact |
|---------|--------|
| **Testability** | Services are pure logic, easy to unit test without CLI mocking |
| **Maintainability** | cli.py: 2600 → ~300 lines |
| **Reusability** | Core providers shared across domains |
| **Isolation** | Domains can evolve independently |
| **Onboarding** | Clear layer responsibilities, easier to navigate |
| **Extensibility** | New domain = new package, same patterns |

---

## References

- sdbt source: `/Users/dug/.local/share/uv/tools/sdbt/lib/python3.13/site-packages/dbt_cli/`
- pts source: `/Users/dug/pattern-stack-workspace/backend-patterns/pts/`
- Test coverage report: `make coverage` in backend-patterns
