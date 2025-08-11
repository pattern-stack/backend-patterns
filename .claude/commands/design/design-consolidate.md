# Design Consolidation Workflow

## Purpose
Transform exploratory design drafts into organized, production-ready documentation.

## Consolidation Process

### Step 1: Assess Current State
```bash
# List all design drafts
ls -la .claude/ai-docs/

# Check for related docs
grep -r "PATTERN_NAME" docs/
```

### Step 2: Organize Structure
Create logical folder hierarchy:

```
docs/
├── architecture/      # Core architecture decisions
├── patterns/         # Pattern designs (like we just did)
├── implementation/   # Technical implementation details
├── decisions/        # ADRs (Architecture Decision Records)
└── examples/         # Code examples and use cases
```

### Step 3: Consolidation Actions

#### A. Merge Related Documents
When you have multiple versions exploring the same concept:

```markdown
# From:
.claude/ai-docs/auth-design-v1.md
.claude/ai-docs/auth-design-v2.md
.claude/ai-docs/auth-design-jwt.md

# To:
docs/architecture/authentication-design.md  (consolidated)
docs/architecture/archive/auth-design-v1-archived.md
```

#### B. Extract Common Examples
Pull out examples into dedicated files:

```markdown
# From: Multiple docs with scattered examples
# To: docs/examples/pattern-combinations.md
```

#### C. Create Synthesis Documents
Combine insights from exploration:

```markdown
# Multi-Pattern Examples (like we created)
- Takes concepts from multiple drafts
- Shows how they work together
- Provides comprehensive examples
```

### Step 4: Document Relationships

Create an index or README that shows relationships:

```markdown
# docs/patterns/README.md

## Pattern Documentation

### Core Documents
- `abstraction-analysis.md` - The 7 core patterns
- `progressive-enhancement.md` - Development stages
- `framework-architecture-v2.md` - Technical architecture

### Supporting Documents
- `multi-pattern-examples.md` - How patterns combine
- `roadmap.md` - Implementation timeline

### Archived
- `framework-architecture-v1-archived.md` - Original approach
```

### Step 5: Clean Commit Strategy

```bash
# Commit 1: Move and organize
git add docs/
git commit -m "docs: Organize design documentation structure"

# Commit 2: Archive outdated
git add docs/*/archive/
git commit -m "docs: Archive superseded design documents"

# Commit 3: Add synthesis
git add docs/examples/ docs/patterns/*-examples.md
git commit -m "docs: Add synthesis and example documents"
```

## Consolidation Triggers

Use consolidation when:
1. **Design stabilizes** - Exploration phase is complete
2. **Patterns emerge** - Same concepts appear across documents
3. **Ready to share** - Moving from internal to team docs
4. **Before implementation** - Final review before coding

## Example Command

**User**: "Let's consolidate the authentication designs. We have 3 drafts in .claude/ai-docs/"

**AI Actions**:
1. Reviews all 3 drafts
2. Identifies common decisions
3. Creates consolidated document with:
   - Chosen approach
   - Key decisions
   - Rejected alternatives (in appendix)
4. Archives originals
5. Updates any references

## Template: Consolidated Document

```markdown
# [Topic] Design

## Overview
[Consolidated understanding]

## Chosen Approach
[The selected design from exploration]

## Key Decisions
1. [Decision 1]: [Reasoning]
2. [Decision 2]: [Reasoning]

## Implementation Guide
[Consolidated from all drafts]

## Examples
[Best examples from exploration]

## Appendix: Considered Alternatives
### Alternative 1: [Name]
[Brief description and why rejected]

### Alternative 2: [Name]
[Brief description and why rejected]

## References
- Original exploration: [archived locations]
- Related documents: [links]
```

## Benefits

1. **Clean Documentation**: One source of truth per topic
2. **Preserved History**: Archives maintain decision trail
3. **Reduced Redundancy**: Eliminates duplicate information
4. **Clear Navigation**: Organized structure aids discovery
5. **Team Ready**: Polished for sharing with others
