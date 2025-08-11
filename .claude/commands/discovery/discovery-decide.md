# Discovery: Decide & Document

## Purpose
Transform analysis into formal decisions using Architecture Decision Records (ADRs).

## ADR Creation Process

### Step 1: Create ADR from Analysis

```markdown
# ADR-[NUMBER]: [Decision Title]

Date: [YYYY-MM-DD]
Status: [Proposed | Accepted | Rejected | Superseded]
Discovery: [Link to discovery docs]

## Context
[Background from discovery problem statement]

## Decision
We will [specific decision made].

## Consequences

### Positive
- [Good outcome 1]
- [Good outcome 2]

### Negative
- [Tradeoff 1]
- [Tradeoff 2]

### Neutral
- [Side effect that's neither good nor bad]

## Alternatives Considered

### [Alternative 1]
- **Description**: [What it is]
- **Pros**: [Benefits]
- **Cons**: [Drawbacks]
- **Reason for rejection**: [Why we didn't choose this]

### [Alternative 2]
[Same structure]

## Implementation Notes
- [Key implementation consideration]
- [Important technical detail]
- [Migration strategy if applicable]

## References
- Discovery documents: `.claude/ai-docs/discovery-[topic]-*.md`
- Related ADRs: [Links to related decisions]
- External resources: [Links to articles, docs]
```

### Step 2: Link Decisions

Create a decision log that tracks relationships:

```markdown
# Decision Log

## Active Decisions

| ADR | Title | Date | Related | Status |
|-----|-------|------|---------|--------|
| ADR-001 | Use Row-Level Security for Multi-tenancy | 2024-08-09 | ADR-002, ADR-003 | Accepted |
| ADR-002 | Implement Tenant Context in JWT | 2024-08-09 | ADR-001 | Accepted |

## Decision Dependencies

```mermaid
graph TD
    ADR001[ADR-001: Row-Level Security] --> ADR002[ADR-002: JWT Context]
    ADR001 --> ADR003[ADR-003: Query Filters]
    ADR002 --> ADR004[ADR-004: Auth Middleware]
```
```

### Step 3: Create Implementation Plan

From the decision, create an implementation plan:

```markdown
# Implementation Plan: [Decision Title]

## Overview
Implementing [ADR-XXX decision]

## Phases

### Phase 1: Foundation (Week 1)
- [ ] Task 1: [Specific task]
- [ ] Task 2: [Specific task]
- [ ] Task 3: [Specific task]

### Phase 2: Core Implementation (Week 2)
- [ ] Task 4: [Specific task]
- [ ] Task 5: [Specific task]

### Phase 3: Testing & Validation (Week 3)
- [ ] Task 6: [Specific task]
- [ ] Task 7: [Specific task]

## Success Criteria
- [ ] All tests passing
- [ ] Performance benchmarks met
- [ ] Documentation updated
- [ ] Team trained on new approach

## Rollback Plan
If issues arise:
1. [Rollback step 1]
2. [Rollback step 2]
3. [Rollback step 3]
```

## Example Decision

**User**: "Let's document the decision to use row-level security for multi-tenancy"

**AI Creates**: `docs/decisions/ADR-001-multitenancy-row-level-security.md`

```markdown
# ADR-001: Use Row-Level Security for Multi-Tenancy

Date: 2024-08-09
Status: Accepted
Discovery: .claude/ai-docs/discovery-multitenancy-*.md

## Context
Pattern Stack needs to support multi-tenant applications. After exploring three approaches (row-level security, schema-per-tenant, and hybrid sharding), we need to choose an implementation strategy for the MVP.

## Decision
We will implement multi-tenancy using row-level security with a tenant_id column on all tenant-scoped tables, enforced through SQLAlchemy query filters.

## Consequences

### Positive
- Fastest implementation path to MVP
- Single schema simplifies migrations
- Well-understood pattern with good library support
- Can support 1000+ tenants without connection pool issues

### Negative
- All queries must include tenant filter (risk of data leaks if missed)
- Indexes become larger (include tenant_id)
- Cannot easily do per-tenant schema customization

### Neutral
- Will require careful query performance monitoring
- May need to migrate to schema-per-tenant for enterprise customers

## Alternatives Considered

### Schema-per-Tenant
- **Description**: Each tenant gets their own database schema
- **Pros**: Complete isolation, per-tenant customization
- **Cons**: Complex migrations, connection pool limits
- **Reason for rejection**: Over-engineered for MVP, can migrate later if needed

### Hybrid Sharding
- **Description**: Groups of tenants share schemas
- **Pros**: Balance of isolation and efficiency
- **Cons**: Complex implementation and operations
- **Reason for rejection**: Too complex for initial implementation

## Implementation Notes
- Add tenant_id to BaseModel mixin
- Create TenantContext for request handling
- Implement automatic query filters in repository layer
- Add tenant validation to all API endpoints

## References
- Discovery: .claude/ai-docs/discovery-multitenancy-*.md
- Related: ADR-002 (JWT tenant context)
- External: [Django's approach to multi-tenancy]
```

## Benefits

1. **Traceable Decisions**: Clear path from exploration to decision
2. **Future Reference**: Why we chose what we chose
3. **Change Management**: Easy to supersede with new ADRs
4. **Team Alignment**: Everyone understands the decision
5. **Implementation Ready**: Clear path to action items
