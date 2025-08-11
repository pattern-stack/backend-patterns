# Discovery Workflow

## Overview

The Discovery workflow is a structured process for exploring technical decisions, documenting choices, and converting them into actionable work items.

## Workflow Stages

```mermaid
graph LR
    A[Discovery Init] --> B[Explore]
    B --> C[Analyze]
    C --> D[Decide/ADR]
    D --> E[Create Issues]
    E --> F[Implement]
```

## Complete Process

### 1. Initialize Discovery (`discovery-init.md`)
Start with a clear problem statement and success criteria.

**Trigger**: "Let's start a discovery on [topic]"

**Creates**:
- Context document with problem statement
- Success criteria
- Initial exploration notes

### 2. Explore Options
Create multiple approach documents in `.claude/ai-docs/`:
- Different technical approaches
- Prototypes and experiments
- Research findings

**Working Directory**: `.claude/ai-docs/discovery-*`

### 3. Analyze Findings (`discovery-analyze.md`)
Compare approaches systematically.

**Trigger**: "Let's analyze the [topic] approaches"

**Creates**:
- Comparison matrix
- Tradeoff analysis
- Risk assessment
- Recommendation

### 4. Document Decision (`discovery-decide.md`)
Create formal ADR from chosen approach.

**Trigger**: "Let's document the decision for [topic]"

**Creates**:
- ADR document in `docs/decisions/`
- Implementation plan
- Success criteria

### 5. Generate Issues (`discovery-to-issues.md`)
Convert plan to Linear/GitHub issues.

**Trigger**: "Convert the [topic] decision to issues"

**Creates**:
- Epic with full context
- Feature-level issues
- Task-level issues
- Proper hierarchy and links

## Example Full Workflow

```bash
# Day 1: Start
User: "Let's start a discovery on caching strategy"
AI: Creates discovery-caching-context.md

# Day 2-3: Explore
AI: Creates multiple approach documents
- discovery-caching-redis.md
- discovery-caching-memcached.md
- discovery-caching-hybrid.md

# Day 4: Analyze
User: "Let's analyze the caching approaches"
AI: Creates comparison matrix and recommendation

# Day 5: Decide
User: "Let's go with Redis. Document the decision"
AI: Creates ADR-004-redis-caching.md

# Day 6: Plan
User: "Convert this to Linear issues"
AI: Creates epic and 12 tasks in Linear

# Day 7+: Implement
Team works on tasks with full context
```

## File Organization

```
project/
├── .claude/
│   └── ai-docs/
│       └── discovery-*/          # Exploration drafts
├── docs/
│   ├── decisions/
│   │   └── ADR-*.md             # Formal decisions
│   └── architecture/
│       └── [topic]-design.md    # Final designs
└── implementation/
    └── [topic]-plan.md          # Implementation plans
```

## Key Principles

1. **Explore Before Deciding**: Multiple approaches before commitment
2. **Document Decisions**: ADRs capture the "why"
3. **Traceable Work**: Issues link back to decisions
4. **Progressive Refinement**: Each stage builds on previous
5. **Team Alignment**: Clear communication throughout

## Integration with Other Workflows

### With Design Workflow
- Discovery explores technical approaches
- Design workflow explores architectural patterns
- Both can create ADRs

### With Linear Workflow
- Discovery generates epics and tasks
- Linear workflow tracks implementation
- Status updates link back to ADRs

### With Code Workflow
- Implementation follows discovery decisions
- Code reviews reference ADRs
- Changes that violate ADRs are flagged

## Commands

| Command | Purpose | Creates |
|---------|---------|---------|
| `discovery-init` | Start exploration | Context document |
| `discovery-analyze` | Compare approaches | Analysis matrix |
| `discovery-decide` | Document decision | ADR |
| `discovery-to-issues` | Generate work items | Linear/GH issues |

## Success Metrics

- **Clear Decisions**: Every major technical choice has an ADR
- **Complete Implementation**: All ADR decisions become issues
- **Team Understanding**: Everyone knows why we chose what we chose
- **Reduced Rework**: Decisions stick because they're well-researched

## Tips

1. **Don't Rush**: Take time to explore properly
2. **Include Team**: Share discoveries for feedback
3. **Reference ADRs**: Link them in PRs and issues
4. **Revisit Decisions**: ADRs can be superseded
5. **Keep Scope Focused**: One discovery per major decision
