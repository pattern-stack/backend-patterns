# Core Concepts - The Four Layers

This section explains each layer of Atomic Architecture in detail. Read these in order to understand how the layers work together.

## Learning Path

1. **[Atoms - Foundation Layer](./01-ATOMS.md)** (10 min)
   - Shared utilities and infrastructure
   - Database connections, auth, external clients
   - The foundation everything builds on

2. **[Features - Domain Layer](./02-FEATURES.md)** (10 min)
   - Business logic and data models
   - Self-contained domains
   - Where your core logic lives

3. **[Molecules - Orchestration Layer](./03-MOLECULES.md)** (10 min)
   - API facades with permissions
   - Workflow orchestration
   - The bridge between features

4. **[Organisms - Interface Layer](./04-ORGANISMS.md)** (5 min)
   - HTTP endpoints, CLI, WebSockets
   - Thin adapters to external world
   - Where requests enter your system

5. **[Molecular Contexts Story](./05-MOLECULAR_CONTEXTS_STORY.md)** (10 min)
   - How workflows found their home
   - The evolution to molecular contexts
   - Why this pattern emerged

## Quick Visual

```
┌─────────────────────────────────────────┐
│         ORGANISMS (Interface)           │
│   HTTP • GraphQL • CLI • WebSocket      │
├─────────────────────────────────────────┤
│         MOLECULES (Orchestration)       │
│   Permissions • Workflows • Events      │
├─────────────────────────────────────────┤
│          FEATURES (Domain)              │
│   Models • Services • Business Logic    │
├─────────────────────────────────────────┤
│           ATOMS (Foundation)            │
│   Database • Auth • Cache • APIs        │
└─────────────────────────────────────────┘
```

## The Key Rule

**Dependencies flow DOWN, never UP:**
- Organisms can import from Molecules, Features, and Atoms
- Molecules can import from Features and Atoms
- Features can import from Atoms
- Atoms import from no other layers

This single rule prevents most architectural problems.

[Start with Atoms →](./01-ATOMS.md)