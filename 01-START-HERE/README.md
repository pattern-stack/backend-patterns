# Welcome to Backend Patterns 👋

## You're in the Right Place If...

- ✅ You're tired of choosing between "simple" and "scalable"
- ✅ You want an architecture that grows with your application
- ✅ You believe in pragmatic solutions over academic purity
- ✅ You've felt the pain of over-engineered systems

## What You'll Learn

This guide teaches you **Atomic Architecture** - a four-layer pattern that scales naturally from monolith to microservices without rewrites.

### The Journey

```
Day 1: Simple monolith with clear structure
Month 6: Teams working independently on features  
Year 1: Extract first microservice (if needed)
Year 2: Network of services sharing patterns
```

The same code. The same patterns. Just reorganized as you grow.

## The Philosophy in 3 Minutes

### 1. The 80/20 Rule

We discovered that **80% of backend code is simple CRUD**. It doesn't need dependency injection. It doesn't need complex patterns. It just needs to read and write data.

So we optimized for the 80%:
```python
# Simple service - most of your code
class UserService:
    def __init__(self, db):
        self.db = db
    
    async def create(self, data):
        user = User(**data)
        self.db.add(user)
        return user
```

The 20% that needs complexity? It gets it. But we don't force that complexity everywhere.

### 2. Four Layers, Clear Purpose

```
Organisms (Interface Layer)      → HTTP endpoints, CLI commands
    ↓
Molecules (Orchestration Layer)  → Permission checks, workflows
    ↓
Features (Domain Layer)          → Business logic, data access
    ↓
Atoms (Foundation Layer)         → Shared utilities, infrastructure
```

Code flows down. Never up. This simple rule prevents most architectural problems.

### 3. Natural Evolution

Your molecules (orchestration) naturally cluster into contexts:

```
molecules/
├── apis/               # Simple CRUD facades
└── catalog_context/    # Related workflows group together
    ├── api_facade.py
    ├── workflow_facade.py
    └── workflows/
```

When a context needs to scale independently, it's ready to extract as a microservice. No rewriting. Just move the folder.

## Your First Hour

### 10 Minutes: Philosophy & Vision
Read [The Atomic Vision](./THE_ATOMIC_VISION.md) to understand why we built this and how it solves real problems.

### 5 Minutes: Architecture Overview  
Scan [Architecture Summary](./ARCHITECTURE_SUMMARY.md) for the quick technical overview.

### 45 Minutes: Build Something
Jump to [Feature Module Template](../03-PATTERNS/FEATURE_MODULE_TEMPLATE_V2.md) and build your first feature.

## Common Questions

### "Is this another framework?"
No. It's a pattern. Use it with FastAPI, Flask, or any Python framework. We provide examples with FastAPI because it's modern and popular.

### "Do I need to use all of this?"
Start with the four folders (atoms, features, molecules, organisms) and the import rules. Add patterns as you need them.

### "What if I already have a codebase?"
See our [Migration Guide](../05-ADVANCED/MIGRATION_GUIDE.md). You can adopt this incrementally.

### "How is this different from DDD/Clean Architecture/etc?"
We took the best ideas and made them pragmatic. Less theory, more "this is how you actually build it."

## Next Steps

Ready to dive deeper? Continue to:
1. [The Atomic Vision](./THE_ATOMIC_VISION.md) - The complete philosophy
2. [Core Concepts](../02-CORE-CONCEPTS/01-ATOMS.md) - Understand each layer
3. [Build Something](../03-PATTERNS/FEATURE_MODULE_TEMPLATE_V2.md) - Jump into code

---

> 💡 **Remember**: This architecture is about enabling change, not preventing it. Start simple. Grow naturally. Never rewrite.

[Continue to The Atomic Vision →](./THE_ATOMIC_VISION.md)