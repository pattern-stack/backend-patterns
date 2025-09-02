# PatternStack 2.5 — Backend Pattern Overview (WIP)

- Status: WIP draft for current + near-term state
- Scope: Full backend pattern across atoms → features → molecules → organisms → core
- Source baseline: `.claude/ai-docs/architecture.md` and repository as‑is

## Executive Summary

PatternStack 2.5 formalizes a clean layered architecture with production‑ready atoms, focused features, rich domain entities, and thin organisms. It adds strong foundations for API ergonomics (exceptions, pagination, versioning), data safety (hashing, JWT, rate limiting), eventing, testing, and a core layer that discovers, validates, and enforces architecture rules. Near‑term tasks complete the infrastructure subsystems (cache/rate limit Redis backends), permissions, BaseService, and pattern refinements (defaults, inheritance, soft delete).

## Architecture Map

- Atoms: Foundation building blocks, environment adapters, patterns
- Features: Model + schemas + service for one bounded data entity
- Molecules: Domain entities that compose multiple services; API facades
- Organisms: Interfaces (HTTP/CLI/etc.), DI, middleware
- Core: Loader, registry, validator for architecture and discovery

See reference model in `.claude/ai-docs/architecture.md:1` and implementation in this repo.

## Core Layer

- Loader: Auto‑discovers components and metadata for all layers: `pattern_stack/core/loader.py:1`
- Registry: Programmatic registry and component metadata store: `pattern_stack/core/registry.py:1`
- Validator: Import rules, naming, structure checks with file‑level validation: `pattern_stack/core/validator.py:1`
- CLI: Architecture validation entrypoint: `pattern_stack/organisms/cli/validate.py:1`

Key guarantees
- Enforces down‑only imports: organisms → molecules → features → atoms
- Blocks cross‑feature imports inside features
- Flags naming and structure violations for CI/CLI use

## Atoms Layer

Categories and highlights

- API
  - Exceptions + standardized responses: `pattern_stack/atoms/api/exceptions.py:1`, `pattern_stack/atoms/api/responses.py:1`
  - Pagination models + helpers: `pattern_stack/atoms/api/pagination.py:15`
  - Versioning (APIRouter wrapper, providers, middleware): `pattern_stack/atoms/api/versioning.py:1`

- Config
  - Central Pydantic settings, security/caching/limits, storage, observability: `pattern_stack/atoms/config/settings.py:1`
  - Sub‑configs: API, database, auth, preferences: `pattern_stack/atoms/config/__init__.py:1`

- Data
  - Async engine + sync fallback, pooling, env‑driven config: `pattern_stack/atoms/data/database.py:1`
  - Async session manager + factory: `pattern_stack/atoms/data/session.py:1`
  - Base/mixins and declarative base: `pattern_stack/atoms/data/mixins.py:1`, `pattern_stack/atoms/data/models.py:1`

- Security
  - Hashing and password rules: `pattern_stack/atoms/security/hashing.py:1`
  - JWT utilities + blacklist integration: `pattern_stack/atoms/security/jwt.py:1`
  - Permissions scaffolding + audit logging: `pattern_stack/atoms/security/permissions.py:1`, `pattern_stack/atoms/security/audit.py:1`
  - Rate limiting (memory backend, Redis planned): `pattern_stack/atoms/security/rate_limit.py:1`

- Events (Infrastructure subsystem)
  - Store base + backends (memory/db), service, factory, models, types:
    - `pattern_stack/atoms/events/base.py:1`, `pattern_stack/atoms/events/backends/`
    - `pattern_stack/atoms/events/service.py:1`, `pattern_stack/atoms/events/factory.py:1`, `pattern_stack/atoms/events/models.py:1`, `pattern_stack/atoms/events/types.py:1`

- Shared
  - TTL cache manager (L1, Redis planned): `pattern_stack/atoms/shared/cache.py:1`
  - Infrastructure subsystems design and migration path: `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md:1`

- Patterns
  - Base + specializations for domain data patterns and change/event tracking:
    - BasePattern: `pattern_stack/atoms/patterns/base.py:1`
    - EventPattern: `pattern_stack/atoms/patterns/event.py:1`
    - ActorPattern: `pattern_stack/atoms/patterns/actor.py:1`
    - CatalogPattern: `pattern_stack/atoms/patterns/catalog.py:1`
    - RelationalPattern: `pattern_stack/atoms/patterns/relational.py:1`
    - CategoricalPattern: `pattern_stack/atoms/patterns/categorical.py:1`
  - Pattern service generation scaffolding: `pattern_stack/atoms/patterns/services.py:1`

Import rules enforced by core validator ensure atoms are leaf dependencies.

## Features Layer

Principles
- One service per model/bounded entity
- CRUD + entity‑specific data operations only; no permissions; no cross‑feature logic
- Organized models/schemas/service, consistent naming and typing

Implemented features

- Users
  - Model + schemas + data service: `pattern_stack/features/users/models.py:1`, `.../schemas/`, `.../service.py:1`
  - Service capabilities include create/get/update/delete, lookups, pagination, password change with hashing gates

- Auth
  - Token/session models: `pattern_stack/features/auth/models.py:1`
  - Auth service for token issuance/validation/refresh and session tracking: `pattern_stack/features/auth/service.py:1`

Planned consolidation
- Add `BaseService` to reduce repeated CRUD boilerplate and standardize behavior (see TODO in `CODEGEN_STANDARDS.md:540`)

## Molecules Layer

Two roles
- Entities: Rich domain objects that compose multiple feature services and atoms to expose cohesive behavior
- API facades: Permission‑aware wrappers shaping responses and validating pagination

Implemented

- UserEntity: `pattern_stack/molecules/entities/user.py:1`
  - Orchestrates UserService + AuthService + (stubbed) PermissionService
  - Enriched data (permissions, metadata, profile completeness), caching via shared cache
  - Login, password change, permission checks, list/paginate helpers
  - Contains stubs for future: email sends, sessions, token flows

- UserAPI: `pattern_stack/molecules/apis/user.py:1`
  - Implements `EntityAPIBase` contract (`pattern_stack/molecules/apis/base.py:1`)
  - Field‑level visibility per viewer (public/owner/admin)
  - Rate limiting hooks and audit logging on operations
  - Pagination validation and shaping helpers

## Organisms Layer

HTTP + CLI
- FastAPI app factory with exceptions, CORS, request logging, health/ready: `pattern_stack/main.py:1`
- API dependencies for DB and pagination: `pattern_stack/organisms/api/dependencies/database.py:1`, `.../pagination.py:1`
- CLI validator for architecture boundaries: `pattern_stack/organisms/cli/validate.py:1`

Health/Ready
- `/health`: static status
- `/ready`: probes DB connectivity, module availability, optional cache status (gracefully degrades when not configured)

## Events & Change Tracking

- High‑level event service with typed categories (change/state/business) and filters/stats API: `pattern_stack/atoms/events/service.py:1`, `.../types.py:1`
- Backends under `atoms/events/backends` with DB models tuned for analytics and retention
- Patterns integrate event emission for domain changes where appropriate

## API Ergonomics

- Standardized error shape via custom exceptions and handlers wired in `main.py`
- Request pagination contract (query deps + model + info helpers)
- Response shaping at API facade layer for field‑level permissions
- API versioning utilities available for versioned routers and deprecation flows

## Security Posture

- Password hashing and complexity validation
- JWT utilities with JTI tracking/blacklist in DB
- Rate limiting (in‑memory) with planned Redis backend
- Audit logging for permissions and data access with structured log payloads

## Testing & Quality

- Pytest plugin, fixtures, and markers under `pattern_stack/testing/`
- Extensive unit tests for atoms, features, molecules, CLI
- Architecture tests validate import boundaries and patterns
- Make targets: `make test`, `make test-fast`, `make test-parallel`, coverage to 80%+

## Database & Migrations

- Alembic config `alembic/` with example versions for events and performance indexes
- Data layer abstracts engine/session config for async SQLAlchemy + pooling
- Models use typed columns, UTC timestamps, and indexing for hot paths

## What’s New Since v2.1 (Highlights)

- Molecule/API patterns formalized in codebase (UserEntity/UserAPI)
- API ergonomics: richer pagination utilities and standardized exceptions
- Events service + types + DB backend with analytics/stats helpers
- Core architecture loader/validator and CLI wiring
- FastAPI app with robust exception handlers and readiness checks

## 2.5 Tasks “Cut Already” (Planned/In‑Progress)

Tracked via TODOs and docs inline. Representative items:

- Infrastructure Subsystems (Phase 1)
  - Redis backend for cache subsystem; maintain TTL/LRU contract
  - Redis backend for rate limiter; drop‑in replacement for in‑memory
  - Reference: `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md:1`

- Permissions & Identity
  - Replace stub PermissionService in `UserEntity` with real feature (BE‑40)
  - Add role/permission persistence and checks; integrate with API facades
  - Expand audit trails for permission grants/denials

- Auth & Notifications
  - Email send hooks on user create (BE‑41)
  - Session listing/termination + revoke tokens on password change (BE‑42, BE‑45)
  - Replace token stubs in UserEntity login flow with real AuthService calls (BE‑44)
  - Enriched metadata: last_login, subscription info, etc. (BE‑43)

- Feature Services
  - Introduce `BaseService` for standardized CRUD: `CODEGEN_STANDARDS.md:540`

- Pattern Framework Refinements
  - Field defaults via `Pattern.field_defaults` (BE‑59)
  - Typed profiles with Pydantic (BE‑61)
  - Make base patterns abstract; avoid table collisions (BE‑62)
  - Fix pattern config inheritance across methods (BE‑63)
  - Soft delete support at BasePattern level

- Security & Limits
  - Harden rate‑limit policies; route decorators and IP/user keys
  - Move infra‑backed limits into subsystem; add metrics

## Usage & Conventions

- Project structure: `pattern_stack/` by Atomic Architecture; entrypoint `pattern_stack/main.py:1`
- Commands (uv via Make):
  - Dev install: `make install-dev`
  - Test: `make test` (80% coverage threshold)
  - Lint/format/types: `make lint`, `make format`, `make type-check`
  - CI locally: `make ci` or `make ci-docker`
  - DB/migrations: `make db-up`, `make migration msg="add_users"`, `make migrate`

## Acceptance Criteria for 2.5

- Architecture validator and CLI pass across repository (0 violations)
- Redis backends implemented behind factories with no API changes; tests cover memory/redis parity
- User permissions feature replaces stubs; field‑level visibility preserved
- Auth flows fully wired end‑to‑end (login, refresh, revoke, session ops)
- BaseService in use by at least Users/Auth to reduce duplicated CRUD
- Pattern framework updated (defaults, abstract, inheritance, soft delete) with tests

## Open Questions (WIP)

- API versioning adoption plan per route set and deprecation policy
- Scope of events analytics and retention policies per category
- Whether to expose entity APIs directly over MCP/GraphQL in 2.5 or defer
- Standard decorators for rate‑limit and audit at organism layer

## References

- Baseline architecture: `.claude/ai-docs/architecture.md:1`
- Roadmap and phases: `.claude/ai-docs/pattern-stack-roadmap.md:108`
- Infrastructure subsystems: `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md:1`
- Codegen gaps and TODOs: `CODEGEN_STANDARDS.md:540`
- Example entity/API: `pattern_stack/molecules/entities/user.py:1`, `pattern_stack/molecules/apis/user.py:1`

> This document will evolve as the remaining Phase 1/2 tasks land. Marked WIP until all “cut already” items above are merged and validated in CI.
