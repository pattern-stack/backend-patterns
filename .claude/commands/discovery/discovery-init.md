# Discovery: Initialize

## Purpose
Start a structured discovery process for new features, architectural decisions, or technical investigations.

## Process

### Step 1: Create Discovery Context
Initialize a discovery with clear scope and goals.

```markdown
# Discovery: [Topic Name]
Date Started: [YYYY-MM-DD]
Status: Exploring

## Problem Statement
[What problem are we trying to solve?]

## Success Criteria
- [ ] [What does success look like?]
- [ ] [Measurable outcome]
- [ ] [Clear deliverable]

## Constraints
- [Time, technical, or resource constraints]
- [Must work with existing X]
- [Cannot change Y]

## Initial Thoughts
[Brain dump of initial ideas]
```

### Step 2: Create Exploration Docs
Start creating drafts in `.claude/ai-docs/`:
- `discovery-[topic]-approach-1.md`
- `discovery-[topic]-approach-2.md`
- `discovery-[topic]-tradeoffs.md`

### Step 3: Track Questions
Maintain a questions log:

```markdown
## Open Questions
- [ ] How does this affect performance?
- [ ] What's the migration path?
- [ ] Does this work with our current auth system?

## Answered Questions
- [x] Can we use existing libraries? → Yes, [library] works
```

## Example Usage

**User**: "Let's start a discovery on how Pattern Stack should handle multi-tenancy"

**AI Creates**: `.claude/ai-docs/discovery-multitenancy-context.md`

```markdown
# Discovery: Multi-Tenancy Support
Date Started: 2024-08-09
Status: Exploring

## Problem Statement
Pattern Stack needs to support multi-tenant applications where data isolation
and tenant-specific customization are critical.

## Success Criteria
- [ ] Complete data isolation between tenants
- [ ] Minimal performance impact
- [ ] Easy tenant onboarding
- [ ] Support for tenant-specific configurations

## Constraints
- Must work with SQLAlchemy
- Cannot require schema changes for new tenants
- Should support 1000+ tenants

## Initial Thoughts
- Row-level security might be simplest
- Schema-per-tenant provides best isolation
- Hybrid approach could balance both
```

## Discovery Phases

1. **Exploring** - Gathering information, creating drafts
2. **Analyzing** - Comparing approaches, identifying tradeoffs
3. **Deciding** - Making choices, creating ADRs
4. **Planning** - Creating implementation issues
5. **Complete** - Decision made and documented

## Outputs

Each discovery should produce:
1. Context document (problem and criteria)
2. Exploration documents (approaches)
3. ADR (decision record)
4. Implementation issues (Linear/GitHub)
5. Final documentation (if needed)
