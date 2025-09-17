# ADR-001: Pattern Stack Port Numbering Scheme

## Status
Accepted

## Context
Pattern Stack is a framework that developers use across multiple projects simultaneously. When running services (PostgreSQL, Redis, MinIO, and their UIs) for different projects, port conflicts are inevitable with standard ports (5432, 6379, etc.).

Current problems:
- Developers must manually manage port conflicts when running multiple projects
- No systematic way to predict which ports a project will use
- Error messages when ports conflict are not immediately actionable
- PROJECT_NAME environment variable exists but doesn't automatically solve port conflicts

## Decision
Implement a systematic 5-digit port numbering scheme for all Pattern Stack services following the format: **5XYZZ**

### Port Structure
- **5**: Pattern Stack namespace (constant prefix)
- **X**: Project instance (0-9, supporting 10 concurrent projects)
- **Y**: Service category (0-9)
- **ZZ**: Component/purpose (00-99)

### Service Categories
| Y | Service Category | Description |
|---|-----------------|-------------|
| 0 | PostgreSQL | Database and admin tools |
| 1 | Redis | Cache/queue and admin tools |
| 2 | MinIO | Object storage and console |
| 3-9 | Reserved | Future services |

### Component Codes
| ZZ | Component | Description |
|----|-----------|-------------|
| 00 | Main | Primary service port |
| 01 | UI/Admin | Web interface or admin console |
| 02 | Secondary | Metrics, debug, or secondary API |
| 03-09 | Extra | Service-specific additional ports |
| 10-99 | Reserved | Future expansion |

### Port Calculation Formula
```
PORT = 50000 + (project_id * 1000) + (service_category * 100) + component_code
```

### Default Port Mappings (Project 0)
| Service | Old Port | New Port | Calculation |
|---------|----------|----------|-------------|
| PostgreSQL | 5432 | 50000 | 50000 + 0 + 0 + 00 |
| Adminer | 8080 | 50001 | 50000 + 0 + 0 + 01 |
| Redis | 6379 | 50100 | 50000 + 0 + 100 + 00 |
| RedisInsight | 8001 | 50101 | 50000 + 0 + 100 + 01 |
| MinIO API | 9000 | 50200 | 50000 + 0 + 200 + 00 |
| MinIO Console | 9001 | 50201 | 50000 + 0 + 200 + 01 |

### Project ID Assignment
- Project 0: Default (no PROJECT_NAME or PROJECT_NAME="")
- Project 1-9:
  - Can be explicitly set via PROJECT_ID environment variable
  - Or derived from PROJECT_NAME via hash function: `hash(PROJECT_NAME) % 10`

## Consequences

### Positive
- **Predictable ports**: Developers can calculate ports mentally
- **No conflicts**: Each project gets its own port range (1000 ports)
- **Self-documenting**: Port 51201 immediately tells you: Pattern Stack, Project 1, MinIO Console
- **Scalable**: Room for 10 projects × 10 service types × 100 components
- **High port range**: Avoids conflicts with common services (80, 443, 3000, 8080)
- **PROJECT_NAME aware**: Automatic port assignment based on project name

### Negative
- **High port numbers**: 50000+ may seem unusual (but valid: ports go to 65535)
- **Breaking change**: Existing projects need to migrate from standard ports
- **10 project limit**: Hash collisions possible with >10 concurrent projects
- **Learning curve**: Developers need to understand the new scheme

### Neutral
- **Memorability**: While systematic, specific ports are less memorable than 5432 or 6379
- **Tooling updates**: Database clients may need bookmark updates

## Implementation

### Phase 1: Core Implementation
1. Update `ServicePorts` dataclass with new defaults
2. Enhance `port_manager.py` with project-based calculation
3. Update `ServiceManager` to auto-calculate from PROJECT_NAME

### Phase 2: Configuration
1. Update docker-compose.yml files with new port variables
2. Maintain backward compatibility via environment overrides
3. Add `.env.example` with new port scheme

### Phase 3: Migration Support
1. Create migration guide documentation
2. Add `pts ports migrate` command to show old→new mapping
3. Update error messages to reference the new scheme

## Alternatives Considered

### Alternative 1: 4-digit scheme (3XYZ)
- Range: 30000-39999
- Rejected: Less room for expansion, still high numbers

### Alternative 2: Port offset from standard
- Add `PROJECT_ID * 10` to standard ports
- Rejected: Would conflict with other common services

### Alternative 3: Random available ports
- Scan and use any available ports
- Rejected: Not predictable, hard to document/remember

### Alternative 4: Require manual port configuration
- Make users always specify ports in .env
- Rejected: Poor developer experience

## References
- [IANA Port Number Registry](https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.xhtml)
- [Wikipedia: List of TCP and UDP port numbers](https://en.wikipedia.org/wiki/List_of_TCP_and_UDP_port_numbers)
- Pattern Stack Issue: Multiple project port conflicts

## Decision Date
2024-01-17

## Participants
- Development Team
- Architecture Team