---
tags: [index, documentation]
aliases: ["Documentation Index", "Doc Index"]
created: 2024-01-02
---

# Backend Patterns Documentation Index

> [!important] Backend Patterns v0.2.0
> Major additions in this version:
> - **Molecular Contexts** for organizing orchestration
> - **Readable documentation** explaining the "why"
> - **Scaling guidance** from monolith to microservices
> - **Workflow patterns** with public/private separation

## 📚 Documentation Structure

```
Backend-Patterns/          # This Obsidian vault
├── README.md             # Main documentation hub
├── INDEX.md              # This file
├── ARCHITECTURE_SUMMARY.md # Quick architecture overview
│
├── 📖 Readable Docs (NEW v0.2.0)
├── THE_ATOMIC_VISION.md  # Architecture philosophy & scaling
├── MOLECULAR_CONTEXTS_STORY.md # Why we created contexts
├── SCALING_WITH_ATOMIC.md # Monolith to microservices guide
│
├── patterns/             # Technical patterns
│   ├── README.md         # Pattern index & evolution
│   ├── MOLECULAR_CONTEXTS.md 🆕 # Organizing orchestration
│   ├── WORKFLOW_PATTERNS.md 🆕 # Public/private workflows
│   ├── FEATURE_MODULE_TEMPLATE_V2.md # Feature implementation
│   ├── DEPENDENCY_INJECTION_HYBRID.md # Simple vs Complex
│   └── EVENT_SYSTEM_GLOBAL.md # Global event publishers
│
├── AI Collaboration
├── AI_COLLABORATION_GUIDE.md # How we built this
├── AI_COLLABORATION_PROCESS.md # Session patterns
│
└── ai-docs/              # Original theory
    ├── atomic-architecture-guide.md
    └── atomic-architecture-quick-reference.md
```

## 🚀 Start Here

### For Understanding
1. **Why this architecture?** → [[THE_ATOMIC_VISION|The Atomic Vision]]
2. **Quick technical overview** → [[ARCHITECTURE_SUMMARY|Architecture Summary]]
3. **Why molecular contexts?** → [[MOLECULAR_CONTEXTS_STORY|The Story]]

### For Building
1. **Implement a feature** → [[FEATURE_MODULE_TEMPLATE_V2|Feature Template]]
2. **Organize workflows** → [[MOLECULAR_CONTEXTS|Molecular Contexts]]
3. **Handle dependencies** → [[DEPENDENCY_INJECTION_HYBRID|Hybrid DI]]
4. **Publish events** → [[EVENT_SYSTEM_GLOBAL|Global Events]]
5. **Scale to microservices** → [[SCALING_WITH_ATOMIC|Scaling Guide]]

## 📖 Reading Paths

### Path 1: Understanding the Vision (30 min)
1. [[THE_ATOMIC_VISION|The Atomic Vision]] - Philosophy & future
2. [[MOLECULAR_CONTEXTS_STORY|Molecular Contexts Story]] - Pattern evolution
3. [[ARCHITECTURE_SUMMARY|Architecture Summary]] - Technical overview

### Path 2: Implementation Guide (45 min)
1. [[ARCHITECTURE_SUMMARY|Architecture Summary]] - Quick overview
2. [[FEATURE_MODULE_TEMPLATE_V2|Feature Template]] - Build features
3. [[MOLECULAR_CONTEXTS|Molecular Contexts]] - Organize orchestration
4. [[WORKFLOW_PATTERNS|Workflow Patterns]] - Multi-step processes

### Path 3: Scaling Journey (20 min)
1. [[THE_ATOMIC_VISION|The Atomic Vision]] - Scaling philosophy
2. [[SCALING_WITH_ATOMIC|Scaling Guide]] - Migration strategies
3. [[patterns/MICROSERVICE_EXTRACTION|Extraction Patterns]] - When ready

### Path 4: Deep Dive (2+ hours)
1. All readable docs (vision, story, scaling)
2. All technical patterns
3. [[atomic-architecture-guide|Original Theory]]

## 🔑 Key Concepts

### Core Architecture
- **Atomic Layers**: Atoms → Features → Molecules → Organisms
- **Natural Scaling**: Monolith → Modular → Microservices → Network

### v0.2.0 Additions
- **Molecular Contexts**: Domain-focused orchestration groups
- **Dual Facades**: API facade + Workflow facade per context
- **Public/Private Workflows**: Clear visibility boundaries
- **Context as Boundary**: Natural microservice extraction points

### Pragmatic Patterns
- **Hybrid DI**: Simple (80%) vs Complex (20%) services
- **Global Events**: No injection complexity
- **Schema Organization**: Input, Internal, Output, Specialized

## 🤖 AI Collaboration

- [[AI_COLLABORATION_GUIDE|How We Built This]] - Human-AI collaboration process
- [[AI_COLLABORATION_PROCESS|Session Examples]] - Real prompts and patterns
- Shows how to create architecture docs at scale
- Demonstrates path to AI dev agents

## 🛠 Common Tasks

### Feature Development
- **Create new feature**: [[FEATURE_MODULE_TEMPLATE_V2|Feature Template]]
- **Add to context**: [[MOLECULAR_CONTEXTS#usage-in-organisms|Context Integration]]
- **Create workflow**: [[WORKFLOW_PATTERNS|Workflow Patterns]]

### Service Patterns
- **Simple CRUD service**: Direct instantiation
- **External API service**: Factory pattern with DI
- **Organize related logic**: Create molecular context

### Cross-Cutting
- **Publish events**: Import from `atoms/events`
- **Check permissions**: In molecular API facades
- **Background jobs**: Public workflows via facade

## 📊 Quick Decision Trees

### Service Type Decision
```mermaid
graph TD
    A[New Service] --> B{Dependencies?}
    B -->|DB Only| C[Simple Service]
    B -->|External APIs| D[Complex Service]
    C --> E[Direct Instantiation]
    D --> F[Factory Pattern]
```

### Workflow Organization
```mermaid
graph TD
    A[New Workflow] --> B{Visibility?}
    B -->|Internal Use| C[Private Workflow]
    B -->|External Use| D[Public Workflow]
    C --> E[Context Internal]
    D --> F[Expose via Facade]
```

### Scaling Decision
```mermaid
graph TD
    A[Growing System] --> B{Pain Points?}
    B -->|Team Conflicts| C[Create Contexts]
    B -->|Performance| D[Extract Service]
    B -->|Deployment| E[Modularize]
    C --> F[Molecular Contexts]
    D --> G[Microservice]
    E --> H[Separate Modules]
```

## 🔄 Version History

### v0.1.0 - Pragmatic Foundation
- ✅ Hybrid DI (Simple + Complex)
- ✅ Global Events
- ✅ Feature Templates
- ✅ Clean Permission Model

### v0.2.0 - Scalable Organization (Current)
- 🆕 Molecular Contexts
- 🆕 Workflow Patterns
- 🆕 Readable Documentation
- 🆕 Scaling Guidance
- 🆕 Microservice Extraction

### Future Considerations
- Service mesh patterns
- Distributed tracing
- Advanced saga patterns
- Multi-tenant architecture

## 📝 Notes

- All examples use Python 3.11+ async/await
- TypeScript examples for frontend (coming soon)
- Based on lessons from PrismPOS implementation
- Documentation evolves with implementation

---

> 💡 **Remember**: Start simple, add complexity only when needed!