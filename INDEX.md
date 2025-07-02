---
tags: [index, documentation]
aliases: ["Documentation Index", "Doc Index"]
created: 2024-01-02
---

# Backend Patterns Documentation Index

> [!important] Updated with Hybrid Approach
> Documentation now reflects our pragmatic hybrid patterns:
> - Simple services for basic CRUD (80%)
> - Complex services for external deps (20%)
> - Global events for all features

## 📚 Documentation Structure

```
Backend-Patterns/          # This Obsidian vault
├── README.md             # Main documentation hub
├── INDEX.md             # This file
├── ARCHITECTURE_SUMMARY.md # Quick architecture overview
├── architecture/        # Detailed architecture docs
│   └── BACKEND_ARCHITECTURE.md
├── patterns/           # Development patterns
│   ├── README.md       # Pattern index
│   ├── FEATURE_MODULE_TEMPLATE_V2.md 🆕 # Hybrid approach
│   ├── DEPENDENCY_INJECTION_HYBRID.md 🆕 # Simple vs Complex
│   ├── EVENT_SYSTEM_GLOBAL.md 🆕 # Global events
│   └── [Original patterns for reference]
├── guides/             # How-to guides
│   └── ARCHITECTURE_GUIDE.md
└── api/                # API documentation

ai-docs/                # Original architecture specs
├── atomic-architecture-guide.md      # Full 1000+ line guide
└── atomic-architecture-quick-reference.md # Quick decisions
```

## 🚀 Start Here (Updated Path)

1. **New to the architecture?** → [[ARCHITECTURE_SUMMARY|Architecture Summary]]
2. **Understanding architecture?** → [[ARCHITECTURE_SUMMARY|Architecture Summary]]
3. **Building a feature?** → [[FEATURE_MODULE_TEMPLATE_V2|Feature Template V2]] 🆕
4. **Dependency injection?** → [[DEPENDENCY_INJECTION_HYBRID|Hybrid DI Guide]] 🆕
5. **Event system?** → [[EVENT_SYSTEM_GLOBAL|Global Events]] 🆕

## 📖 Reading Order

### For Developers (Updated)
1. [[ARCHITECTURE_SUMMARY|Architecture Summary]] - 5 min read
2. [[FEATURE_MODULE_TEMPLATE_V2|Feature Template V2]] - Hybrid approach examples
3. [[DEPENDENCY_INJECTION_HYBRID|Hybrid DI]] - When to use each pattern
4. [[EVENT_SYSTEM_GLOBAL|Global Events]] - Event publishing
5. [[ARCHITECTURE_GUIDE|Architecture Guide]] - Development workflow

### For Architects
1. [[BACKEND_ARCHITECTURE|Backend Architecture]] - Full structure guide
2. [[atomic-architecture-guide|Atomic Architecture Guide]] - Complete patterns
3. [[patterns/README|Pattern Evolution]] - How we arrived at hybrid approach

### For Product Managers
1. [[ARCHITECTURE_SUMMARY|Architecture Summary]] - Technical overview
2. [[patterns/README|Pattern Index]] - Development patterns

## 🔑 Key Concepts (Updated)

- **Atomic Architecture**: 4-layer pattern (Atoms → Features → Molecules → Organisms)
- **Hybrid DI**: Simple services (direct) vs Complex services (factory)
- **Global Events**: Convenience publishers, no injection needed
- **Schema Organization**: Input, Internal, Output, Specialized categories

## 🤖 AI Collaboration

- [[AI_COLLABORATION_GUIDE|How We Built This]] - Human-AI collaboration process
- [[AI_COLLABORATION_PROCESS|Session Examples]] - Real prompts and patterns
- Shows how to create architecture docs at scale
- Demonstrates path to AI dev agents

## 🛠 Common Tasks (Updated)

- **Create new feature**: Use [[FEATURE_MODULE_TEMPLATE_V2|Feature Template V2]]
- **Simple CRUD service**: Direct instantiation pattern
- **External API service**: Factory pattern with DI
- **Publish events**: Import from `atoms/events`
- **Handle permissions**: Always in Molecules layer

## 📊 Quick Decision Matrix

```mermaid
graph TD
    A[Decision Point] --> B{Service Type?}
    B -->|CRUD Only| C[Simple Service]
    B -->|External APIs| D[Complex Service]
    
    A --> E{Event Handling?}
    E -->|All Services| F[Global Publishers]
    
    A --> G{Permissions?}
    G -->|All APIs| H[Molecules Layer]
```

## 🔄 Pattern Evolution

| Version | Approach | Status |
|---------|----------|--------|
| V1 | Full DI Everything | ❌ Over-engineered |
| V2 | Hybrid: Simple + Complex | ✅ Current |
| | Global Events | ✅ Pragmatic |
| | API Facades | ✅ Clean permissions |

## 📝 Notes

- All examples use Python 3.11+ async/await
- TypeScript examples for frontend (coming soon)
- Based on lessons from PrismPOS implementation
- Documentation evolves with implementation

---

> 💡 **Remember**: Start simple, add complexity only when needed!