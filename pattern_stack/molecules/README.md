# Molecules Layer

The molecules layer contains cross-entity workflows and API facades that orchestrate multiple features and services together.

## Architecture Overview

The molecules layer sits between features (domain models/services) and organisms (HTTP/API layer):

```
organisms/   → HTTP endpoints, request/response handling
molecules/   → Business logic orchestration, permissions (THIS LAYER)
features/    → Domain models and services
atoms/       → Shared utilities and infrastructure
```

## Key Concepts

- **API Facades**: Wrap feature services with permission-based access control
- **Workflows**: Orchestrate multi-step operations across features
- **Authorization**: Role-based access control for all operations

## Database Session Import

When accessing the database in molecules layer, always import `get_db` from the atoms layer:

```python
from app.atoms.data.session import get_db
```

This ensures consistent database session management across the application.

## Directory Structure

```
molecules/
├── auth/           # Authentication and authorization
│   └── dependencies.py  # Mock auth for development
├── players/        # Player domain orchestration
│   ├── player_api.py    # CRUD with permissions
│   └── import_workflow.py # Bulk import orchestration
└── README.md       # This file
```

## Implementation Guidelines

1. Always use dependency injection for database sessions
2. Wrap all operations with appropriate permission checks
3. Use transactions for multi-step operations
4. Handle errors gracefully and return meaningful responses
5. Keep HTTP-specific concerns in the organisms layer