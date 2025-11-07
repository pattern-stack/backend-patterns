# Pattern Stack Project Configuration

**Purpose**: Centralized configuration for Pattern Stack backend framework commands and workflows.
**Usage**: All atomic commands and orchestrators should reference this file for project-specific paths, validation, and architecture rules.

## Project Overview

**Name**: Pattern Stack Backend Framework
**Type**: Python Framework / Library
**Architecture**: Atomic Architecture v2.1
**Tech Stack**: Python 3.11+, FastAPI, SQLAlchemy 2.0+, PostgreSQL
**Package Manager**: uv
**Testing**: pytest, pytest-cov, pytest-asyncio

## File Structure

### Layer Paths
```
pattern_stack/
├── atoms/              # Shared utilities, infrastructure (domain-agnostic)
│   ├── shared/         # Core dependencies, settings, events
│   ├── data/           # Database layer (SQLAlchemy base, sessions)
│   ├── security/       # Auth, JWT, hashing
│   ├── config/         # Application configuration
│   ├── validators/     # Reusable field validators
│   ├── api/            # API utilities (pagination, responses, exceptions)
│   └── patterns/       # Pattern base classes (BasePattern, ActorPattern, etc)
├── features/           # Data services for specific models (CRUD only)
│   └── {feature}/
│       ├── models.py   # SQLAlchemy models
│       ├── schemas/    # Pydantic schemas
│       ├── service.py  # CRUD service
│       └── repository.py # Data access (optional)
├── molecules/          # Domain entities & orchestration (business logic)
│   ├── entities/       # Domain objects composing multiple services
│   ├── apis/           # Permission facades for entities
│   └── workflows/      # Multi-entity orchestration
└── organisms/          # User interfaces (HTTP, CLI, MCP)
    ├── api/            # FastAPI HTTP APIs
    ├── cli/            # Command-line interfaces
    └── mcp/            # Model Context Protocol interfaces
```

### Test Paths
```
pattern_stack/__tests__/
├── atoms/              # Atom layer tests
├── features/           # Feature layer tests
├── molecules/          # Molecule layer tests
├── organisms/          # Organism layer tests
├── integration/        # Cross-layer integration tests
└── benchmarks/         # Performance benchmarks
```

### Spec Paths
```
specs/
├── issue-BE-{number}-{description}.md    # Feature/bug/chore specs
└── patch/
    └── patch-adw-{id}-{description}.md   # Patch specs from review
```

### Example Application Paths
```
examples/
└── {app_name}/
    ├── features/       # App-specific features
    ├── molecules/      # App-specific entities
    └── organisms/      # App-specific UIs
```

## Validation Commands

### Code Quality Gates (Sequential Execution)

**1. Format** (Auto-fix)
```bash
make format
# Runs: ruff format .
# Auto-commits if changes made
```

**2. Lint** (Report issues)
```bash
make lint
# Runs: ruff check --select ALL .
# Checks: Unused imports, style violations, complexity, security
```

**3. Type Check** (Strict mode)
```bash
make typecheck
# Runs: mypy --strict pattern_stack/ examples/
# Requires: 100% type coverage
```

**4. Architecture Validation** (Layer rules)
```bash
make validate
# Runs: Pattern Stack architecture validator
# Checks: Import directions, layer boundaries, Atomic Architecture rules
```

**5. Test Suite** (Coverage required)
```bash
make test-ci
# Runs: Exactly as GitHub Actions CI
# Phases:
#   1. Parallel tests (excluding benchmarks, pattern integration)
#   2. Sequential pattern integration tests
#   3. Benchmarks
# Requires: 80% minimum coverage
```

### Combined Quality Check
```bash
make ci
# Runs: lint + typecheck + validate + test-ci
# Must pass before PR creation
```

### Development Helpers
```bash
make test-watch       # Auto-rerun tests on file changes
make test-fast        # Quick tests (exclude slow tests)
make test-unit        # Unit tests only
make test-integration # Integration tests only
make test-benchmark   # Performance benchmarks only
```

## Architecture Rules (Atomic Architecture v2.1)

### Framework Scope

**Pattern Stack is an atoms-only framework**. The framework provides building blocks in the `atoms/` layer. Users build their own features, molecules, and organisms in their applications.

### Layer Dependencies (Unidirectional Flow)
```
Organisms ────→ Molecules ────→ Features ────→ Atoms (Framework)
   (UI)        (Business Logic)   (CRUD)    (Utilities)
   ↑                ↑                 ↑
  YOUR CODE       YOUR CODE        YOUR CODE   FRAMEWORK
```

**Rules for User Applications**:
- ✅ Organisms CAN import from: Molecules, Features, Atoms
- ✅ Molecules CAN import from: Features, Atoms
- ✅ Features CAN import from: Atoms ONLY (preferably atoms/shared/)
- ✅ Atoms CAN import from: Other atoms ONLY (preferably atoms/shared/)
- ❌ NEVER import backwards (e.g., Atoms importing Features)
- ❌ NEVER cross-import within same layer (e.g., Feature A importing Feature B)

### Framework Layer (Atoms)

**Pattern Stack provides (atoms/ layer)**:
- Application factory (`atoms/app/`: create_app, lifespan, middleware, health endpoints)
- Pattern base classes (`atoms/patterns/`: BasePattern, CatalogPattern, ActorPattern, EventPattern, etc.)
- Infrastructure subsystems (`atoms/cache/`: memory/Redis backends)
- Database layer (`atoms/data/`: sessions, base models, database manager)
- Security utilities (`atoms/security/`: JWT, hashing, password verification)
- API utilities (`atoms/api/`: pagination, exceptions, responses)
- Configuration (`atoms/config/`: Settings, environment management)
- Validators (`atoms/validators/`: field validators)
- Shared utilities (`atoms/shared/`: events, logging, utilities)

### User Application Layers

**You build (in your application)**:

**Features** - Data services:
- ONE model/table per feature
- Pure CRUD operations
- NO business logic
- NO cross-feature dependencies
- Service + Repository pattern
- Import from: Atoms only

**Molecules** - Domain entities:
- Compose multiple feature services
- Business logic and orchestration
- Domain-specific workflows
- Permission facades (APIs)
- Import from: Features + Atoms

**Organisms** - User interfaces:
- HTTP APIs (FastAPI routers)
- CLI commands
- MCP servers
- NO business logic (delegate to Molecules)
- Import from: Molecules + Features + Atoms

### Import Examples

**✅ CORRECT (User Application Code)**:
```python
# In my_app/features/users/service.py
from pattern_stack.atoms.data import AsyncSession  # Framework atom
from pattern_stack.atoms.security import hash_password  # Framework atom
from pattern_stack.atoms.patterns import BasePattern  # Framework atom

# In my_app/molecules/entities/user_profile.py
from my_app.features.users import UserService  # Your feature
from my_app.features.preferences import PreferenceService  # Your feature
from pattern_stack.atoms.cache import get_cache  # Framework atom

# In my_app/organisms/api/users.py
from my_app.molecules.entities import UserProfile  # Your molecule
from my_app.features.users import UserResponse  # Your feature
from pattern_stack.atoms.app import create_app  # Framework atom
```

**❌ INCORRECT**:
```python
# In my_app/features/users/service.py
from my_app.features.preferences import PreferenceService  # ❌ Feature → Feature

# In pattern_stack/atoms/cache/redis.py (framework code)
from my_app.features.users import User  # ❌ Framework → User code

# In my_app/molecules/entities/user.py
from my_app.molecules.entities import Organization  # ❌ Molecule → Molecule
```

## Testing Strategy

### Test Requirements

**Coverage**:
- Minimum: 80% overall coverage
- New code: 90%+ coverage preferred
- Critical paths: 100% coverage + edge cases

**Test Types**:
1. **Unit Tests**: Isolated component testing, mocked dependencies
2. **Integration Tests**: Cross-layer interactions, real database (testcontainers)
3. **Benchmarks**: Performance regression detection

**TDD Requirements** (when applicable):
- **Bugs**: TDD required (write failing test first)
- **Features**: TDD optional but recommended
- **Refactoring**: Maintain existing test coverage

### Test Fixtures

Use `pattern_stack.testing` utilities:
```python
from pattern_stack.testing import async_session_fixture, test_user_factory
```

## Guidance Documents

### Primary References
- `CLAUDE.md` - Main project guidance for AI assistants
- `.claude/docs/agentic-workflow-architecture.md` - Workflow system architecture
- `.claude/patterns/core-principles.md` - Development principles
- `.claude/patterns/commit-patterns.md` - Git commit standards

### Architecture Documentation
- `docs/FIELD_ABSTRACTION.md` - Field pattern usage
- `docs/patterns/pattern-stack-framework-architecture-v2.md` - Framework architecture
- `docs/patterns/ADR-001-pattern-stack-framework-design.md` - Architecture decisions

### For Specific Patterns
- `docs/patterns/catalog-pattern-guide.md` - Catalog pattern implementation
- `docs/patterns/pattern-stack-pattern-configuration.md` - Pattern configuration
- `docs/patterns/pattern-stack-progressive-enhancement.md` - Progressive enhancement

## Commit Standards

### Format
```
<type>(<scope>): <description> (BE-XXX)

[optional body]

[optional footer]
```

### Types
- `feat`: New feature
- `fix`: Bug fix
- `refactor`: Code restructuring
- `test`: Test additions/changes
- `docs`: Documentation updates
- `chore`: Maintenance tasks

### Scopes
Use layer-specific scopes:
- `atoms/<component>`: e.g., `atoms/cache`, `atoms/security`
- `features/<feature>`: e.g., `features/users`, `features/tasks`
- `molecules/<component>`: e.g., `molecules/entities`, `molecules/workflows`
- `organisms/<interface>`: e.g., `organisms/api`, `organisms/cli`

### Examples
```
feat(features/users): add user profile CRUD service (BE-101)
fix(atoms/cache): correct Redis connection timeout handling (BE-102)
test(molecules/entities): add comprehensive user entity tests (BE-103)
docs: update field abstraction guide with new patterns (BE-104)
```

## Development Workflow

### Standard Flow
1. Create Linear issue with proper labels (`type:feature`, `layer:*`)
2. Create feature branch: `feature/BE-XXX-description`
3. Generate spec in `specs/issue-BE-XXX-*.md`
4. Implement following spec (TDD if applicable)
5. Run quality gates: `make ci`
6. Create PR with spec links
7. Merge when approved + CI passes

### TDD Flow (for bugs)
1. Create failing test reproducing bug
2. Run `make test-ci` - verify failure
3. Implement minimal fix
4. Run `make test-ci` - verify pass
5. Refactor for quality
6. Run `make ci` - full validation

## Tool Configuration

### Package Management
```bash
uv sync --extra dev --extra test  # Install dependencies
uv add <package>                   # Add runtime dependency
uv add --dev <package>             # Add dev dependency
```

### Pre-commit Hooks
```bash
make pre-commit-install  # Install hooks
make pre-commit-run      # Run manually
```

### Database
```bash
make db-up              # Start PostgreSQL
make db-reset           # Reset database
make migrate            # Run migrations
make db-shell           # PostgreSQL CLI
```

## Common Patterns

### Creating a New Feature
```
1. Model in features/{name}/models.py (extends BasePattern)
2. Schemas in features/{name}/schemas/ (Pydantic)
3. Service in features/{name}/service.py (extends BaseService)
4. Tests in pattern_stack/__tests__/features/{name}/
5. Validation: make ci
```

### Creating a New Molecule Entity
```
1. Entity in molecules/entities/{name}.py (composes Feature services)
2. Tests in pattern_stack/__tests__/molecules/entities/
3. Optional: API facade in molecules/apis/
4. Validation: make ci
```

### Creating a New Organism API
```
1. Router in organisms/api/{name}.py (FastAPI)
2. Tests in pattern_stack/__tests__/organisms/api/
3. Register in organisms/api/__init__.py
4. Validation: make ci
```

## Project-Specific Notes

### Field Abstraction
Use `Field()` helper instead of raw SQLAlchemy:
```python
from pattern_stack.atoms.patterns import Field

class User(BasePattern):
    name = Field(str, required=True, max_length=100)
    email = Field(str, unique=True, required=True)
    age = Field(int, min=0, max=150, nullable=True)
```

### Pattern Configuration
Configure patterns via `Pattern` inner class:
```python
class User(BasePattern):
    class Pattern:
        entity = "user"
        reference_prefix = "USR"
        track_changes = True
```

### Async First
All services and repositories should be async:
```python
async def get_user(session: AsyncSession, user_id: UUID) -> User:
    ...
```

## External References

### Linear Integration

**Team**: BE (backend-patterns)

**Labels**: `type:*`, `layer:*`, `domain:*`, `tdd:required`

**Workflow States**: Backlog → Refinement → Ready → In Progress → In Review → Done

**Label Management** (via tp CLI):
```bash
# Discover available labels
tp labels list --team BE
tp update BE-XXX --list-labels

# Add labels (appends to existing)
tp update BE-XXX --add-labels "type:feature,layer:atoms,mvp"

# Replace all labels
tp update BE-XXX --set-labels "type:feature,layer:atoms"

# Remove labels
tp update BE-XXX --remove-labels "mvp"
```

**Status Updates**:
```bash
tp update BE-XXX --status "Refinement"
tp update BE-XXX --status "Ready"
tp update BE-XXX --status "In Progress"
```

### GitHub
- Branch protection: main (requires PR + CI)
- CI: GitHub Actions (runs `make ci`)
- PR template: Links to specs + Linear issues

---

**Last Updated**: 2025-10-26
**Maintained By**: Pattern Stack Team
**For Questions**: See CLAUDE.md or .claude/docs/
