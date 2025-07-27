# Pattern Stack Backend - Claude Context

## Project Overview
**Project**: Pattern Stack - A reusable Atomic Architecture framework extracted from FantasyHoops
**Repository**: backend-patterns
**Status**: Initial packaging phase (branch: initial-packaging)
**Purpose**: Creating a general-purpose backend framework following Atomic Architecture principles

## Linear Project Management Status

### Current State (as of 2025-07-27)
- **Linear Team**: backend-patterns - Created but EMPTY
- **GitHub Issues**: None created
- **Project Tracking**: Not yet implemented
- **Linear Integration**: Planned but not active

### Architecture Summary

### Atomic Architecture Layers
1. **Atoms**: Shared utilities and infrastructure
   - `data/`: Database connections, base models, sessions
   - `security/`: Authentication, hashing, JWT tokens
   - `api/`: Pagination, responses, exceptions, versioning
   - `validators/`: Common validation utilities
   - `shared/`: Events, settings, infrastructure

2. **Features**: Domain models and services
   - `users/`: User data management (models, schemas, CRUD)
   - `auth/`: Authentication infrastructure (JWT operations)

3. **Molecules**: Business logic orchestration
   - `entities/`: Domain entities with business logic
   - `workflows/`: Complex business processes
   - `apis/`: API facades with permissions

4. **Organisms**: HTTP/API layer
   - `api/v1/`: FastAPI routers and endpoints

### Key Specifications
- **Package Plan**: `.claude/specs/pattern-stack-package-plan.md`
- **Deliverables**:
  - Core framework package
  - Built-in authentication system
  - Testing utilities and base classes
  - CLI tools for project management
  - Architecture validation tools

## Development Focus
- Extracting reusable patterns from FantasyHoops application
- Creating `pattern-stack` Python package
- Removing all domain-specific code (NBA, fantasy sports)
- Building generic authentication and user management
- Establishing plugin system for extensibility

## Package Structure Goals
```
pattern-stack/
├── pattern_stack/          # Core framework
├── tests/                  # Framework tests
├── docs/                   # Architecture documentation
├── examples/               # Usage examples
└── pyproject.toml         # Package configuration
```

## Next Steps
1. Set up Linear project tracking for framework development
2. Create issues for package extraction tasks
3. Track progress on removing domain-specific code
4. Document architecture patterns for reuse