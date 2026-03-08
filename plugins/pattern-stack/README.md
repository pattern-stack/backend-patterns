# Pattern Stack Plugin for Claude Code

Progressive disclosure knowledge base and agent team for building applications on the Pattern Stack framework (Atomic Architecture v2.1).

## Install

```bash
# Add the marketplace
/plugin marketplace add pattern-stack/backend-patterns

# Install the plugin
/plugin install pattern-stack@pattern-stack-plugins
```

Or install directly from the repo subdirectory:
```bash
/plugin install pattern-stack/backend-patterns --path plugins/pattern-stack
```

## What's Included

### Skills (Knowledge Base)

| Skill | Lines | Covers |
|-------|-------|--------|
| **SKILL.md** (L0) | 158 | Architecture overview, layer rules, pattern types, decision guides — always loaded |
| `patterns-and-fields.md` | 286 | All 6 pattern types, Field parameters, services, context/scopes |
| `building-features.md` | 224 | Feature structure, model → schema → service flow |
| `building-molecules.md` | 236 | Entities, workflows, API facades, exceptions |
| `building-organisms.md` | 278 | Facades, REST routers, webhooks, app factory, DI, CLI |
| `infrastructure-subsystems.md` | 333 | Jobs, cache, storage, events, integrations, broadcast |
| `testing-patterns.md` | 300 | Fixtures, factories, markers, layer-specific patterns |
| `project-bootstrap.md` | 298 | pyproject.toml, settings, alembic, docker, Makefile |

### Agents (Team)

| Agent | Role | Mode |
|-------|------|------|
| **architect** | Explores codebase, produces implementation plans/specs | Read-only |
| **builder** | TDD implementation following specs, runs quality gates | Read-write |
| **reviewer** | Architecture compliance, test quality, convention checks | Read-only |

## Progressive Disclosure

The knowledge base is designed with two levels:

- **L0** (`SKILL.md`): Loaded automatically. Gives any agent enough context to understand Pattern Stack architecture, choose the right pattern type, and know which L1 doc to consult.
- **L1** (topic docs): Loaded per-task. Each doc covers one domain in depth — an agent building a feature reads `building-features.md`, not the full 2,389 lines.

## Architecture Quick Reference

```
Organisms  →  Molecules  →  Features  →  Atoms
(interfaces)  (business)    (data CRUD)   (framework)
```

- **Atoms**: Framework building blocks (patterns, cache, jobs, security)
- **Features**: Single-model data services (one feature = one table)
- **Molecules**: Compose features into domain entities and workflows
- **Organisms**: Thin facades + REST/CLI interfaces

Dependencies flow **down only**. No upward imports. No cross-feature imports.
