# Discovery: Convert to Issues

## Purpose
Transform decisions and implementation plans into actionable Linear/GitHub issues.

## Issue Generation Process

### Step 1: Break Down Implementation

From the ADR and implementation plan, identify:

```markdown
## Work Breakdown

### Epic/Milestone
- **Title**: [High-level goal from ADR]
- **Description**: Implementing [ADR-XXX]
- **Success Criteria**: [From implementation plan]

### Features (Large Tasks)
1. **Foundation Setup**
   - Database changes
   - Base classes
   - Configuration

2. **Core Implementation**
   - Main functionality
   - Business logic
   - API endpoints

3. **Testing & Validation**
   - Unit tests
   - Integration tests
   - Performance tests

### Tasks (Individual Issues)
- Specific, actionable items
- Can be completed in 1-2 days
- Clear acceptance criteria
```

### Step 2: Issue Templates

#### Epic Template
```markdown
## 🎯 Overview
[Context from ADR]

## 📊 Scope
Implementation of [ADR-XXX: Title]

## 🏗️ Technical Details
- **Approach**: [Chosen approach from decision]
- **Key Components**: [List main parts]
- **Dependencies**: [What this needs]

## 📈 Success Criteria
- [ ] [Criterion from implementation plan]
- [ ] [Another criterion]

## 📋 Child Issues
- [ ] #[issue]: [Title]
- [ ] #[issue]: [Title]

## 🔗 References
- ADR: [Link to ADR document]
- Discovery: [Link to discovery docs]
```

#### Task Template
```markdown
## 📋 Task Description
[Specific task from implementation plan]

## 🔍 Current State
[What exists now]

## 📝 Acceptance Criteria
- [ ] [Specific, testable criterion]
- [ ] [Another criterion]

## 🛠️ Implementation Steps
1. [Step 1]
2. [Step 2]
3. [Step 3]

## 🧪 Testing Requirements
- [ ] Unit tests for [component]
- [ ] Integration test for [flow]

## ⏱️ Time Estimate
[X hours/days]

## 🏷️ Labels
- Type: [task/feature/bug]
- Priority: [high/medium/low]
- Component: [atoms/features/molecules]
```

### Step 3: Issue Creation Commands

For Linear:
```bash
# Create epic
pattern-stack create-epic "Implement Multi-Tenancy Support" \
  --adr ADR-001 \
  --milestone "Q3 2024"

# Create tasks
pattern-stack create-tasks-from-plan implementation-plan.md \
  --parent-epic "Implement Multi-Tenancy Support" \
  --assign-to team
```

For GitHub:
```bash
# Create milestone
gh issue create-milestone "Multi-Tenancy Implementation" \
  --due "2024-09-01"

# Create issues from template
gh issue create --template epic.md \
  --title "Implement Row-Level Security" \
  --milestone "Multi-Tenancy Implementation"
```

### Step 4: Issue Hierarchy

```
Epic: Implement Multi-Tenancy (BE-30)
├── Feature: Database Foundation (BE-31)
│   ├── Task: Add tenant_id to models (BE-32)
│   ├── Task: Create migration scripts (BE-33)
│   └── Task: Add indexes (BE-34)
├── Feature: Query Filtering (BE-35)
│   ├── Task: Create TenantContext (BE-36)
│   ├── Task: Add repository filters (BE-37)
│   └── Task: Validate all queries (BE-38)
└── Feature: Testing (BE-39)
    ├── Task: Unit tests for filters (BE-40)
    ├── Task: Integration tests (BE-41)
    └── Task: Performance benchmarks (BE-42)
```

## Example Conversion

**User**: "Convert the multi-tenancy decision to Linear issues"

**AI Actions**:

1. **Creates Epic**:
```markdown
Title: Implement Row-Level Security Multi-Tenancy
Description: [Full epic template with ADR reference]
Labels: epic, architecture, security
```

2. **Creates Features**:
```markdown
BE-31: Database Foundation for Multi-Tenancy
BE-35: Tenant Query Filtering System
BE-39: Multi-Tenancy Testing Suite
```

3. **Creates Tasks**:
```markdown
BE-32: Add tenant_id column to BaseModel
BE-33: Create tenant_id migration for existing tables
BE-34: Add composite indexes for tenant queries
[... continues for all tasks]
```

4. **Links Everything**:
- Tasks linked to parent features
- Features linked to epic
- Epic references ADR
- All items have time estimates

## Issue Management

### Labels to Apply
- `from-discovery` - Came from discovery process
- `has-adr` - Has formal decision record
- `architecture` - Architectural change
- Component labels: `atoms`, `features`, etc.

### Tracking Progress
```markdown
## Discovery → Implementation Tracking

| Discovery | ADR | Epic | Status |
|-----------|-----|------|--------|
| Multi-tenancy | ADR-001 | BE-30 | In Progress |
| Caching Strategy | ADR-002 | BE-45 | Planned |
| API Versioning | ADR-003 | BE-60 | Backlog |
```

## Benefits

1. **Traceability**: Issues link back to decisions
2. **Completeness**: Nothing falls through cracks
3. **Team Clarity**: Everyone knows what to build
4. **Progress Tracking**: Clear hierarchy of work
5. **Scope Management**: Bounded by ADR decision
