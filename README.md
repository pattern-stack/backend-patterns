# Backend Patterns

Architectural patterns and documentation for Python backend development using the Atomic Architecture pattern with a pragmatic hybrid approach.

## Overview

This repository contains comprehensive documentation for building scalable Python backends with:
- **Atomic Architecture**: 4-layer pattern for clean separation of concerns
- **Hybrid Dependency Injection**: Simple services (80%) vs Complex services (20%)
- **Global Event System**: Pragmatic event publishing without over-engineering
- **Schema Organization**: Consistent structure for data validation

## Quick Start

1. **New to Atomic Architecture?** → Start with [Architecture Summary](./ARCHITECTURE_SUMMARY.md)
2. **Building a feature?** → Use [Feature Module Template V2](./patterns/FEATURE_MODULE_TEMPLATE_V2.md)
3. **Dependency injection questions?** → See [Hybrid DI Guide](./patterns/DEPENDENCY_INJECTION_HYBRID.md)
4. **Event system?** → Check [Global Events Pattern](./patterns/EVENT_SYSTEM_GLOBAL.md)

## Documentation Structure

```
Backend-Patterns/
├── ARCHITECTURE_SUMMARY.md      # 5-minute architecture overview
├── architecture/                # Detailed architecture docs
│   └── BACKEND_ARCHITECTURE.md  # Complete structure guide
├── patterns/                    # Development patterns
│   ├── FEATURE_MODULE_TEMPLATE_V2.md    # Feature implementation
│   ├── DEPENDENCY_INJECTION_HYBRID.md   # DI patterns
│   └── EVENT_SYSTEM_GLOBAL.md           # Event system
├── guides/                      # How-to guides
│   └── ARCHITECTURE_GUIDE.md   # Development workflow
└── ai-docs/                     # Original specifications
    ├── atomic-architecture-guide.md
    └── atomic-architecture-quick-reference.md
```

## Core Concepts

### Atomic Architecture Layers

1. **Atoms** - Foundation utilities (database, auth, events)
2. **Features** - Domain business logic (users, projects, etc.)
3. **Molecules** - Orchestration & permissions (APIs, workflows)
4. **Organisms** - External interfaces (HTTP, CLI, WebSocket)

### Hybrid Approach

- **Simple Services**: Direct instantiation for basic CRUD operations
- **Complex Services**: Factory pattern for external dependencies
- **Global Events**: Convenience publishers without dependency injection
- **Pragmatic Choices**: Start simple, add complexity only when needed

## Key Patterns

### Service Implementation
```python
# Simple Service (80% of cases)
class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

# Complex Service (20% of cases)  
class SyncService:
    def __init__(self, api_client: APIClient, cache: Redis):
        self.api_client = api_client
        self.cache = cache
```

### Event Publishing
```python
from app.atoms.events import publish_user_created

# Just call the global publisher
await publish_user_created(
    user_id=user.id,
    organization_id=user.organization_id
)
```

### Permission Checks
```python
# Always in Molecules layer
@require_permission("read:users")
async def get_user(self, db, user_id, current_user):
    service = UserService(db)
    return await service.get_by_id(user_id)
```

## Technology Stack

These patterns are designed for:
- **Language**: Python 3.11+
- **Framework**: FastAPI
- **Database**: PostgreSQL with SQLAlchemy
- **Validation**: Pydantic
- **Testing**: Pytest

## Philosophy

This architecture embraces pragmatism over purity:
- Start with simple solutions
- Add complexity only when justified
- Maintain clear boundaries between layers
- Optimize for developer productivity

## How This Was Built

This documentation was created through effective human-AI collaboration. See:
- [[AI_COLLABORATION_GUIDE|AI Collaboration Guide]] - How we built this
- [[AI_COLLABORATION_PROCESS|Detailed Process]] - Session examples

## Contributing

This is a living document that evolves with real-world usage. Contributions based on practical experience are welcome.

## License

**PROPRIETARY** - This repository contains proprietary architectural patterns.

- Copyright © 2024 Doug (via Pattern Stack)
- **NO COMMERCIAL USE** permitted
- See [LICENSE](./LICENSE) and [COPYRIGHT](./COPYRIGHT.md) for full terms
- For licensing inquiries, contact through Pattern Stack