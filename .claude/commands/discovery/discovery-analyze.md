# Discovery: Analyze

## Purpose
Systematically analyze exploration findings and prepare for decision-making.

## Analysis Framework

### Step 1: Gather All Explorations
List all discovery documents:
```bash
ls -la .claude/ai-docs/discovery-*
```

### Step 2: Create Comparison Matrix

```markdown
# Discovery Analysis: [Topic]

## Approaches Comparison

| Approach | Pros | Cons | Effort | Risk |
|----------|------|------|--------|------|
| Option 1 | - Pro 1<br>- Pro 2 | - Con 1<br>- Con 2 | Low/Med/High | Low/Med/High |
| Option 2 | - Pro 1<br>- Pro 2 | - Con 1<br>- Con 2 | Low/Med/High | Low/Med/High |

## Evaluation Criteria

| Criteria | Weight | Option 1 | Option 2 | Option 3 |
|----------|--------|----------|----------|----------|
| Performance | High | ✅ Good | ⚠️ OK | ❌ Poor |
| Maintainability | High | ⚠️ OK | ✅ Good | ✅ Good |
| Scalability | Medium | ✅ Good | ✅ Good | ⚠️ OK |
| Implementation Time | Low | ❌ Long | ✅ Short | ⚠️ Medium |

## Tradeoffs

### If we choose Option 1:
- **We get**: [Benefits]
- **We lose**: [Drawbacks]
- **We accept**: [Tradeoffs]

### If we choose Option 2:
- **We get**: [Benefits]
- **We lose**: [Drawbacks]
- **We accept**: [Tradeoffs]
```

### Step 3: Identify Key Decision Points

```markdown
## Critical Decisions

### Decision 1: [Specific choice needed]
- **Options**: A vs B
- **Recommendation**: A because [reasoning]
- **Implications**: [What this means for the system]

### Decision 2: [Another choice]
- **Options**: X vs Y vs Z
- **Recommendation**: Y because [reasoning]
- **Implications**: [What this means]

## Dependencies

- **Requires first**: [What must be in place]
- **Blocks**: [What this blocks]
- **Relates to**: [Related decisions/systems]
```

### Step 4: Risk Assessment

```markdown
## Risk Analysis

### Technical Risks
| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Database migration complexity | Medium | High | Create rollback plan |
| Performance degradation | Low | High | Benchmark before/after |

### Business Risks
| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| User disruption | Low | Medium | Feature flag rollout |
```

## Analysis Outputs

### Required Outputs
1. **Comparison matrix** - All options side by side
2. **Recommendation** - Clear choice with reasoning
3. **Tradeoff summary** - What we gain/lose
4. **Risk assessment** - What could go wrong

### Optional Outputs
- Cost analysis
- Timeline comparison
- Prototype results
- Benchmark data

## Example Analysis

**User**: "Let's analyze the multi-tenancy approaches"

**AI Creates**: `.claude/ai-docs/discovery-multitenancy-analysis.md`

```markdown
# Discovery Analysis: Multi-Tenancy

## Approaches Comparison

| Approach | Pros | Cons | Effort | Risk |
|----------|------|------|--------|------|
| Row-Level Security | - Simple implementation<br>- Single schema<br>- Easy backups | - Risk of data leaks<br>- Complex queries<br>- Index bloat | Low | Medium |
| Schema-per-Tenant | - Complete isolation<br>- Simple queries<br>- Per-tenant customization | - Migration complexity<br>- Resource overhead<br>- Connection pool limits | High | Low |
| Hybrid (Sharding) | - Balance of isolation<br>- Scalable<br>- Flexible | - Complex implementation<br>- Operational overhead | High | Medium |

## Recommendation

**Recommended**: Row-Level Security with strict validation

**Reasoning**:
1. Fastest to implement for MVP
2. Can migrate to schema-per-tenant later if needed
3. Well-understood pattern with good library support
4. Meets our 1000+ tenant requirement

**Key Tradeoff**: Accepting query complexity for implementation speed
```

## Next Steps

After analysis is complete:
1. Review with stakeholders
2. Document decision in ADR
3. Create implementation plan
4. Generate issue tickets
