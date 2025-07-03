# Backend Patterns - Learning Path

A pragmatic guide to building scalable Python backends with Atomic Architecture.

## 🎯 Start Here - Choose Your Path

### 🚀 "I want to build something NOW"
→ Jump to [03-PATTERNS/FEATURE_MODULE_TEMPLATE_V2.md](./03-PATTERNS/FEATURE_MODULE_TEMPLATE_V2.md)

### 📚 "I want to understand the architecture"
→ Start with [01-START-HERE/README.md](./01-START-HERE/README.md)

### 🔄 "I'm refactoring an existing system"
→ See [05-ADVANCED/MIGRATION_GUIDE.md](./05-ADVANCED/MIGRATION_GUIDE.md)

## 📖 Learning Path

### 1️⃣ START HERE (10 minutes)
Begin your journey with the philosophy and overview:
- [Welcome & Philosophy](./01-START-HERE/README.md)
- [The Atomic Vision](./01-START-HERE/THE_ATOMIC_VISION.md) - Why we built this
- [Quick Architecture Overview](./01-START-HERE/ARCHITECTURE_SUMMARY.md) - 5-minute summary

### 2️⃣ CORE CONCEPTS (30 minutes)
Understand the four layers and how they work together:
- [Atoms - Foundation Layer](./02-CORE-CONCEPTS/01-ATOMS.md)
- [Features - Domain Layer](./02-CORE-CONCEPTS/02-FEATURES.md)
- [Molecules - Orchestration Layer](./02-CORE-CONCEPTS/03-MOLECULES.md)
- [Organisms - Interface Layer](./02-CORE-CONCEPTS/04-ORGANISMS.md)
- [The Molecular Contexts Story](./02-CORE-CONCEPTS/05-MOLECULAR_CONTEXTS_STORY.md)

### 3️⃣ PATTERNS (Reference)
Technical patterns for daily development:
- [Feature Module Template V2](./03-PATTERNS/FEATURE_MODULE_TEMPLATE_V2.md) ⭐
- [Dependency Injection - Hybrid](./03-PATTERNS/DEPENDENCY_INJECTION_HYBRID.md)
- [Event System - Global](./03-PATTERNS/EVENT_SYSTEM_GLOBAL.md)
- [Molecular Organization](./03-PATTERNS/MOLECULAR_ORGANIZATION.md)
- [Workflow Patterns](./03-PATTERNS/WORKFLOW_PATTERNS.md)

### 4️⃣ EXAMPLES (Learn by Doing)
Complete implementations with explanations:
- [Catalog Context Example](./04-EXAMPLES/catalog_context/) - Full molecular context
- [Simple CRUD Example](./04-EXAMPLES/simple_crud/) - Basic feature implementation
- [Testing Strategies](./04-EXAMPLES/testing/)

### 5️⃣ ADVANCED (When You Need It)
Scaling, extraction, and advanced topics:
- [Scaling with Atomic](./05-ADVANCED/SCALING_WITH_ATOMIC.md)
- [Microservice Extraction](./05-ADVANCED/MICROSERVICE_EXTRACTION.md)
- [Migration Guide](./05-ADVANCED/MIGRATION_GUIDE.md)

## 🎭 What Makes This Different?

### The 80/20 Rule
- **80% of your code is simple CRUD** → We optimize for simplicity
- **20% needs complexity** → We support it without forcing it everywhere

### Pragmatic Over Pure
- No dependency injection for simple database operations
- Global event publishers instead of injected event buses
- Direct instantiation when it makes sense

### Natural Evolution
```
Monolith → Molecular Contexts → Microservices → Service Network
```
Your code evolves naturally without rewrites.

## 🛠️ Technology Stack

Built for modern Python development:
- **Python 3.11+** with type hints
- **FastAPI** for HTTP APIs
- **SQLAlchemy** for database
- **Pydantic** for validation
- **PostgreSQL** as primary database

## 📚 Quick Reference

### Creating a New Feature?
```bash
# Use our template
cp -r 03-PATTERNS/templates/feature_template features/my_feature
```

### Common Decisions
| Question | Answer | Details |
|----------|--------|---------|
| Service needs only DB? | Simple service | Direct instantiation |
| Service needs external APIs? | Complex service | Use factory pattern |
| Where to check permissions? | Molecules layer | Always in API facades |
| How to publish events? | Global publishers | Import from atoms/events |

## 🤝 Philosophy

> "Start simple. Add complexity only when justified. Never rewrite."

This architecture grew from real-world experience building systems that scale from startup MVPs to enterprise platforms. Every pattern here has been battle-tested.

## 📄 License

**PROPRIETARY** - Copyright © 2024 Doug (via Pattern Stack)
- NO COMMERCIAL USE permitted
- See [LICENSE](./LICENSE) for full terms

---

Ready to start? → [Begin your journey here](./01-START-HERE/README.md) 🚀