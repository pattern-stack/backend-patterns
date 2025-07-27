# Pattern Stack Package Plan (Final)

## Overview

Pattern Stack is a reusable Python framework that implements the Atomic Architecture pattern. It provides a complete authentication system, comprehensive testing utilities, and a robust CI/CD pipeline with performance benchmarking.

## Package Structure

```
pattern-stack/
├── pattern_stack/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── loader.py        # AtomicLoader for plugin discovery
│   │   ├── registry.py      # Domain registry
│   │   └── validator.py     # Architecture validation
│   ├── atoms/
│   │   ├── __init__.py
│   │   ├── shared/          # Core dependencies
│   │   │   ├── __init__.py
│   │   │   ├── events.py    # Event system with pub/sub
│   │   │   ├── config_loader.py  # Configuration file loading
│   │   │   ├── logging.py   # Centralized logging with event integration
│   │   │   └── decorators.py # Common decorators (timer, retry, deprecated)
│   │   ├── config/          # Configuration management
│   │   │   ├── __init__.py
│   │   │   └── settings.py  # Environment-based settings
│   │   ├── data/            # Database layer
│   │   │   ├── __init__.py
│   │   │   ├── base.py      # SQLAlchemy Base and metadata
│   │   │   ├── database.py  # Engine management and connection pooling
│   │   │   ├── session.py   # Session management and get_db dependency
│   │   │   └── mixins.py    # Reusable model mixins (TimestampMixin, etc.)
│   │   ├── exceptions/      # Application-wide exceptions
│   │   │   └── __init__.py  # BaseAppError and common exceptions
│   │   ├── models/          # Shared domain types
│   │   │   ├── __init__.py
│   │   │   ├── enums.py     # Generic enums
│   │   │   └── types.py     # Base type definitions
│   │   ├── security/        # Security utilities
│   │   │   ├── __init__.py
│   │   │   ├── hashing.py   # Password hashing utilities
│   │   │   ├── tokens.py    # JWT token generation/validation
│   │   │   └── permissions.py # Permission decorators and utilities
│   │   ├── validators/      # Reusable validators
│   │   │   ├── __init__.py
│   │   │   ├── common.py    # Common field validators
│   │   │   └── pagination.py # Pagination validators
│   │   └── api/             # API utilities
│   │       ├── __init__.py
│   │       ├── pagination.py
│   │       ├── responses.py
│   │       ├── exception_handlers.py  # FastAPI exception handling
│   │       └── versioning.py
│   ├── features/
│   │   ├── __init__.py
│   │   ├── users/           # User data management
│   │   │   ├── __init__.py
│   │   │   ├── models.py    # User model
│   │   │   ├── schemas.py   # User schemas
│   │   │   └── service.py   # User CRUD operations
│   │   └── auth/            # Authentication infrastructure
│   │       ├── __init__.py
│   │       ├── models.py    # RefreshToken model (if storing tokens)
│   │       ├── schemas.py   # Token, LoginRequest schemas
│   │       └── service.py   # JWT operations, token management
│   ├── molecules/
│   │   ├── __init__.py
│   │   ├── entities/        # Domain entities
│   │   │   ├── __init__.py
│   │   │   └── user.py      # User domain entity
│   │   ├── workflows/       # Business workflows
│   │   │   ├── __init__.py
│   │   │   └── auth_workflow.py  # Login/register/logout orchestration
│   │   └── apis/            # API facades with permissions
│   │       ├── __init__.py
│   │       ├── user_api.py  # User operations with permissions
│   │       └── auth_api.py  # Auth operations with permissions
│   ├── organisms/
│   │   ├── __init__.py
│   │   ├── api/             # REST API interface
│   │   │   ├── __init__.py
│   │   │   ├── deps.py      # Dependency injection
│   │   │   └── v1/
│   │   │       ├── __init__.py
│   │   │       ├── router.py
│   │   │       ├── auth.py   # Auth endpoints
│   │   │       └── users.py  # User endpoints
│   │   └── cli/             # CLI interface
│   │       ├── __init__.py
│   │       ├── main.py      # CLI entry point
│   │       ├── commands/
│   │       │   ├── __init__.py
│   │       │   ├── init.py      # Project initialization
│   │       │   ├── validate.py  # Architecture validation
│   │       │   └── migrate.py   # Migration helpers
│   │       └── utils.py     # CLI utilities
│   └── testing/             # Test framework
│       ├── __init__.py
│       ├── base.py          # BaseServiceTest, BaseAPITest
│       ├── benchmarks.py    # Performance benchmark system
│       ├── fixtures.py      # Common test fixtures
│       ├── factories.py     # Generic test factories
│       └── utils.py         # AtomicArchitectureValidator
├── .github/
│   └── workflows/
│       └── ci.yml           # GitHub Actions CI/CD pipeline
├── pyproject.toml
├── README.md
└── LICENSE
```

## Architecture Principles

### Layer Hierarchy

```
Organisms (User Interfaces)
    ├── api/     # REST API endpoints
    └── cli/     # Command line interface
         ↓
Molecules (Business Logic)
    ├── entities/   # Domain objects
    ├── workflows/  # Orchestration
    └── apis/       # Permission facades
         ↓
Features (Data Services)
    ├── users/   # User CRUD
    └── auth/    # Token management
         ↓
Atoms (Infrastructure)
    ├── shared/     # Core utilities
    ├── config/     # Settings
    ├── data/       # Database
    ├── security/   # Auth utilities
    └── api/        # API helpers
```

### Key Points

1. **CLI is an Organism**: Just like REST APIs, CLI is a user interface that consumes molecules
2. **Unidirectional Dependencies**: Each layer can only import from layers below it
3. **Clean Boundaries**: Each layer has a specific responsibility
4. **No Business Logic in Organisms**: All orchestration happens in molecules

## Core Components

### 1. Integrated Logging and Events System

The framework provides a unified approach to logging and events:

- **Event Bus**: Pub/sub system for decoupled communication
- **Logging**: Centralized configuration with automatic event emission for errors
- **Integration**: Critical logs (ERROR/CRITICAL) automatically emit events for monitoring

### 2. Authentication System

Complete auth implementation across all layers:

- **Features Layer**: Separate `users` and `auth` features for clean separation
- **Molecules Layer**: `AuthWorkflow` orchestrates login/register/logout flows
- **Built-in Security**: Password hashing, JWT tokens, permission decorators

### 3. Performance Benchmark System

Built-in performance regression prevention:

- `@performance_benchmark` decorator for marking critical operations
- Support for time-based and custom metrics
- CI/CD integration for automatic regression detection
- Local tools for developers to check performance

### 4. Architecture Validation

Enforces Atomic Architecture principles:

- Unidirectional dependencies
- No cross-feature imports
- Clean layer boundaries
- Automated validation in CI/CD

## User Interfaces (Organisms)

### REST API

```python
# organisms/api/v1/users.py
from fastapi import APIRouter, Depends
from app.molecules.apis.user_api import UserAPI
from app.organisms.api.deps import get_db, get_current_user

router = APIRouter()

@router.get("/users/{user_id}")
async def get_user(
    user_id: UUID,
    user_api: UserAPI = Depends(get_user_api),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await user_api.get_user(db, user_id, current_user)
```

### CLI

```python
# organisms/cli/commands/init.py
import click
from pattern_stack.molecules.workflows.project_workflow import ProjectWorkflow

@click.command()
@click.argument('project_name')
@click.option('--template', default='basic')
def init(project_name: str, template: str):
    """Initialize a new Pattern Stack project."""
    workflow = ProjectWorkflow()
    workflow.create_project(project_name, template)
    click.echo(f"Created project: {project_name}")
```

## CI/CD Pipeline

GitHub Actions workflow provides:

1. **Test Coverage**: 80% minimum threshold
2. **Code Quality**: Ruff linting, MyPy type checking, Atomic validation
3. **Performance Regression**: Automatic benchmark comparison
4. **Local Verification**: `make ci-local` for pre-push validation

## Installation and Usage

```bash
# Install the package
pip install pattern-stack

# Use the CLI to create a project
pattern-stack init my-project

# Validate architecture
pattern-stack validate

# Run local CI checks
make ci-local
```

## Key Differences from Previous Versions

1. **CLI Placement**: CLI is now correctly placed in `organisms/cli/` as a user interface
2. **Clear Interface Types**: Both REST API and CLI are parallel interfaces in organisms
3. **Consistent Architecture**: All user interfaces follow the same pattern of consuming molecules

## Quality Standards

Every component must:

- Have >90% test coverage (new code)
- Pass all linting and type checks
- Include performance benchmarks (if critical path)
- Follow Atomic Architecture principles
- Include comprehensive documentation

## Success Metrics

The framework succeeds when:

- Projects can start with authentication ready
- Architecture remains clean as projects grow
- Performance doesn't degrade over time
- Developers can focus on business logic
- Tests provide confidence in changes