# Plan - Task Decomposition & Linear Integration

Analyze requirements, decompose into atomic Linear issues with detailed specs, and prepare for implementation.

**Philosophy**: Quality planning prevents rework. Take time to understand deeply, decompose thoughtfully, and document thoroughly.

## Purpose

Transform user requirements into executable plans:
- Interactive requirements discovery
- Thoughtful decomposition into atomic tasks
- Linear issue creation with proper labels and status
- Detailed spec generation for each sub-issue
- Full traceability from requirement to implementation

## Variables

TEAM: BE (backend-patterns)

## Read
.claude/config/project-config.md

## Arguments

- `$1`: Task description (free text) OR Linear issue ID (e.g., BE-50)
- `--auto-accept`: Skip approval step, create issues immediately
- `--shell`: Quick mode - create shell issues only, no specs (status: Backlog)
- `--tdd`: Force TDD mode for all sub-issues
- `--team=<key>`: Override team (default: BE)

## Instructions

**IMPORTANT**: This is an INTERACTIVE command. Use `<ultrathink>` extensively and ask clarifying questions.

### Phase 1: Deep Analysis

**Step 1: Understand the Requirement**

1. If `$1` is a Linear issue ID (e.g., BE-50):
   - Run: `tp show $1 --team BE`
   - Extract: title, description, labels, current status
   - Use as base requirement
2. If `$1` is free text:
   - This is a new requirement from the user
   - No existing Linear context

**Step 2: Ultrathink Analysis**

Use `<ultrathink>` blocks to reason about:
- What problem does this solve?
- Who are the stakeholders/users?
- What are the success criteria?
- What are the technical constraints?
- Which Atomic Architecture layer(s) are affected?
- Are there dependencies on existing code?
- What are the risks and edge cases?

**Step 3: Interactive Requirements Discovery**

Ask clarifying questions until requirements are crystal clear:
- Scope: What's included? What's explicitly excluded?
- Architecture: Which layer (Atoms/Features/Molecules/Organisms)?
- Approach: Any preferred patterns or technologies?
- Constraints: Performance requirements? Backwards compatibility?
- Dependencies: Does this block or depend on other work?
- Testing: Unit only? Integration tests needed? TDD required?

**Continue asking until you have**:
- Clear problem statement
- Clear solution approach
- Understood technical constraints
- Identified all affected components

### Phase 2: Label Discovery

**Step 4: Discover Available Labels**

Run: `tp labels list --team BE`

Parse output for:
- **Issue types**: `type:epic`, `type:feature`, `type:bug`, `type:chore`
- **Layers**: `layer:atoms`, `layer:features`, `layer:molecules`, `layer:organisms`
- **Domains**: `domain:tasks`, `domain:teams`, `domain:sync`, etc.
- **Components**: `component:workflow`, `component:entity`, etc.
- **Priority**: `mvp`, `demo`, `priority:high`
- **TDD**: `tdd:required`, `tdd:optional`

If labels don't exist for your needs, note them for creation.

### Phase 3: Thoughtful Decomposition

**Step 5: Break Down into Epic + Sub-Issues**

Using `<ultrathink>`, decompose the requirement:

**Epic Structure**:
- Title: High-level feature name (e.g., "Add Redis caching to user service")
- Description: Problem, solution approach, success criteria
- Labels: `type:epic`, layer if applicable, domain, priority
- Estimated: Total effort (sum of sub-issues)

**Sub-Issue Structure**:
- Break into ATOMIC units (each can be implemented + tested independently)
- Each sub-issue = ONE clear deliverable
- Sequence matters: foundation → implementation → integration
- Typical breakdown:
  1. Foundation (base classes, utilities, schemas)
  2. Core implementation (models, services, APIs)
  3. Integration (wire into existing code)
  4. Testing (comprehensive test suite)

**Example Decomposition**:
```
Epic: Add Redis caching to user service
├── Sub 1: Create cache abstraction layer (Atoms)
├── Sub 2: Implement Redis cache adapter (Atoms)
├── Sub 3: Add caching to UserService (Features)
├── Sub 4: Add cache invalidation on updates (Features)
└── Sub 5: Add integration tests for caching (Tests)
```

**Step 6: Assign Labels to Each Issue**

For each issue (epic + subs), determine:
- **Type**: epic, feature, bug, chore
- **Layer**: atoms, features, molecules, organisms (if code changes)
- **Domain**: Which domain does this affect?
- **TDD**: Is TDD required? (bugs = yes, features = optional)
- **Priority**: mvp? demo? high priority?

### Phase 4: Proposal & Approval

**Step 7: Present Structure**

Show the user:

```
Proposed Plan
=============

Epic: BE-XXX (to be created)
Title: "Add Redis caching to user service"
Labels: type:epic, layer:features, mvp
Description: [2-3 sentence summary]

Sub-Issues:
1. BE-XXX+1: Create cache abstraction layer
   Labels: type:feature, layer:atoms, tdd:optional
   Summary: Base cache interface and memory implementation

2. BE-XXX+2: Implement Redis cache adapter
   Labels: type:feature, layer:atoms, tdd:required
   Summary: Redis-backed cache with connection pooling

3. BE-XXX+3: Add caching to UserService
   Labels: type:feature, layer:features
   Summary: Integrate cache for read operations

4. BE-XXX+4: Add cache invalidation
   Labels: type:feature, layer:features, tdd:required
   Summary: Invalidate cache on user updates

5. BE-XXX+5: Integration testing
   Labels: type:feature, layer:atoms
   Summary: Comprehensive cache testing

Branch: feature/BE-XXX-redis-user-caching

Specs to be generated:
- specs/issue-BE-XXX-redis-user-caching-epic.md
- specs/issue-BE-XXX+1-cache-abstraction.md
- specs/issue-BE-XXX+2-redis-adapter.md
- specs/issue-BE-XXX+3-user-service-caching.md
- specs/issue-BE-XXX+4-cache-invalidation.md
- specs/issue-BE-XXX+5-cache-testing.md
```

**Step 8: Wait for Approval**

Unless `--auto-accept` flag is provided:
- Ask: "Does this decomposition look correct?"
- Allow user to request changes
- Iterate on the plan until approved

### Phase 5: Generate Issue Definition

**Step 9: Create YAML Definition File**

Generate `issue-plan-{epic-description}.yaml` with the approved structure:

```yaml
epic:
  title: "Epic: {epic title}"
  description: |
    {Full epic description including:
     - Problem statement
     - Solution approach
     - Success criteria
     - List of sub-issues}
  labels: [{epic labels}]  # e.g., [Epic, mvp]
  status: Refinement

  children:
    - title: "{sub-issue-1 title}"
      description: |
        {Detailed description}

        Parent: {Will be set automatically}
      labels: [{sub-issue labels}]  # e.g., [Enhancement, Task]
      status: Refinement

    - title: "{sub-issue-2 title}"
      description: |
        {Detailed description}

        Parent: {Will be set automatically}
      labels: [{labels}]
      status: Refinement

    # ... repeat for all sub-issues
```

**Important:**
- Use actual label names from `tp labels list` for the team
- Include full descriptions (not placeholders)
- Default status is `Refinement` (will change to `Ready` after specs)

### Phase 6: Create Linear Issues

**Step 10: Call /create-issues Command**

```bash
/create-issues issue-plan-{epic-description}.yaml --team {TEAM}
```

This command will:
1. Create the epic
2. Create all sub-issues
3. Link sub-issues to epic
4. Apply labels
5. Set status to Refinement
6. Return JSON with issue numbers

**Step 11: Capture Issue Numbers**

Parse the returned JSON:
```json
{
  "epic": "BE-100",
  "children": ["BE-101", "BE-102", "BE-103", "BE-104", "BE-105"]
}
```

Store these for spec generation in next phase

### Phase 7: Spec Generation

**Step 12: Generate Specs**

**Note**: `/plan` does not create a feature branch. Branch creation happens in `/implement` when commits are made. Specs are generated on the current branch (typically main) and can be reviewed before branching.

1. **Fetch All Issues at Once**:
   ```bash
   # tp show supports batching!
   tp show BE-100 BE-101 BE-102 BE-103 BE-104 BE-105 --team BE
   ```
   - Parse output to extract: issue numbers, titles, descriptions, labels
   - Store issue_json for each

2. **Determine Issue Type for Each**:
   - From parsed labels, check type
   - For now: Focus on `type:feature` (others future work)
   - Epic gets overview spec, subs get detailed specs

3. **Generate Specs** (call atomic command for each):
   ```bash
   # For epic
   /feature BE-100 {issue_json_100}

   # For each sub-issue
   /feature BE-101 {issue_json_101}
   /feature BE-102 {issue_json_102}
   /feature BE-103 {issue_json_103}
   # ... etc
   ```

4. **Capture Spec Paths**:
   - Each /feature call returns: `specs/issue-BE-XXX-{description}.md`
   - Store paths in array for commit message

**Note**: Specs are created on the current branch (typically main) and can be reviewed before branching for implementation.

### Phase 8: Commit Specs

**Step 13: Commit All Specs Together**

**Note**: Specs are typically not committed during `/plan`. They can be reviewed and committed manually, or will be committed as part of `/implement` workflow.

```bash
git add specs/
git commit -m "chore: add implementation plans for BE-{epic} (BE-{epic})

Generated detailed specs for:
- Epic: {epic title}
- Sub-issues: BE-{n}, BE-{n+1}, ...

Branch: feature/BE-{epic}-{name}
Ready for implementation."
```

### Phase 9: Linear Integration

**Step 14: Comment Spec Paths**

For each issue, add comment with spec path:

```bash
tp comment BE-100 "Epic planning complete!

📄 Spec: specs/issue-BE-100-redis-user-caching-epic.md

## Sub-Issues
- BE-101: Cache abstraction layer
- BE-102: Redis adapter
- BE-103: User service caching
- BE-104: Cache invalidation
- BE-105: Integration testing

All specs committed to branch: feature/BE-100-redis-user-caching"

tp comment BE-101 "Implementation spec created: specs/issue-BE-101-cache-abstraction.md

Committed to branch: feature/BE-100-redis-user-caching
Status: Ready for implementation"

# Repeat for each sub-issue
```

**Step 15: Update Status to Ready**

```bash
# Update all issues to Ready status
# Call /create-issues again with updated status, or use tp update
for issue in BE-100 BE-101 BE-102 BE-103 BE-104 BE-105; do
  tp update $issue --status "Ready"
done
```

### Phase 10: Summary Report

**Step 16: Report Results**

Provide summary:

```
Planning Complete! 🎯
===================

Epic Created: BE-100 "Add Redis caching to user service"
Sub-Issues: BE-101, BE-102, BE-103, BE-104, BE-105

📋 Linear: https://linear.app/dugsapps/issue/BE-100
🌿 Branch: feature/BE-100-redis-user-caching

📄 Specs Generated:
  ✅ specs/issue-BE-100-redis-user-caching-epic.md
  ✅ specs/issue-BE-101-cache-abstraction.md
  ✅ specs/issue-BE-102-redis-adapter.md
  ✅ specs/issue-BE-103-user-service-caching.md
  ✅ specs/issue-BE-104-cache-invalidation.md
  ✅ specs/issue-BE-105-cache-testing.md

Status: All issues set to "Ready" ✨

Next Steps:
1. Review specs in specs/ directory
2. Implement: /implement BE-101 BE-102 BE-103 BE-104 BE-105
3. Or implement one at a time: /implement BE-101

All issues are linked in Linear and ready for development!
```

## Shell Mode (--shell flag)

If `--shell` flag provided:

**Simplified Flow**:
1. Do Phase 1-4 (Analysis, Labels, Decomposition, Approval)
2. Create Linear issues with basic titles + 1-2 sentence descriptions
3. Add type labels only
4. Set status to "Backlog"
5. DO NOT create branch
6. DO NOT generate specs
7. DO NOT update to "Ready"

**Use Case**: Quick capture of ideas for later refinement

**Report**:
```
Shell Issues Created
====================

Epic: BE-100 "Add Redis caching"
Subs: BE-101, BE-102, BE-103, BE-104, BE-105

Status: Backlog (not ready for implementation)

To refine later:
  /plan BE-100  (will generate specs and mark Ready)
```

## Error Handling

- **If tp commands fail**: Report error, don't continue
- **If branch exists**: Ask user to use existing or create new name
- **If spec generation fails**: Report which spec failed, clean up
- **If unclear requirements**: Keep asking questions, don't guess
- **If no suitable labels**: Note missing labels, continue with best available

## Integration with Other Commands

- **Before /implement**: Must run /plan first to create specs
- **Before /pr**: Epic should be created via /plan
- **Can call on existing issue**: `/plan BE-50` to add specs to existing issue

## Demo Script

**For tomorrow's demo**:

```
You: /plan "Add Redis caching to user service"

Claude:
  <ultrathink>
  Analyzing requirement...
  - This affects Features layer (UserService)
  - Needs Atoms layer support (cache abstraction)
  - Should be TDD for critical paths
  - ~5 sub-issues needed
  </ultrathink>

  Let me ask some clarifying questions:

  1. Should this be a general caching layer or specific to users?
  2. What's the eviction strategy - TTL based or LRU?
  3. Do you want cache warming on startup?
  4. Should writes be write-through or write-behind?

You: General layer, TTL-based, no warming, write-through

Claude:
  Perfect! Here's the proposed plan...
  [Shows epic + 5 subs with labels]

  Does this decomposition look correct?

You: Yes, proceed

Claude:
  Creating Linear issues...
  ✅ Epic BE-100 created
  ✅ Sub-issues BE-101 through BE-105 created
  ✅ All linked to epic
  ✅ Branch created: feature/BE-100-redis-user-caching
  ✅ Generating specs...
  ✅ Specs committed
  ✅ Linear updated with spec paths
  ✅ All issues set to "Ready"

  Planning Complete! 🎯
  [Full summary with links]

  Next: /implement BE-101 BE-102 BE-103 BE-104 BE-105
```

## Notes

- **Label Support**: available via `tp update --add-labels`
- **Issue Types**: Currently handles `type:feature` only. Add /bug, /chore later
- **Epic Specs**: Epic spec is high-level overview, sub-specs are detailed
- **Iterative**: Can re-run /plan on same epic to refine specs
- **Label Format**: Use hierarchical names like `type:feature`, `layer:atoms`

## Configuration

Read `.claude/config/project-config.md` for:
- Team name
- Label conventions
- Workflow states
- Architecture rules
- File structure

## Success Criteria

✅ Interactive planning with user
✅ Thoughtful decomposition using ultrathink
✅ Linear issues created with proper hierarchy
✅ Labels assigned (when tp supports it)
✅ Detailed specs generated for all issues
✅ Specs committed to feature branch
✅ Linear updated with spec links
✅ All issues marked "Ready"
✅ Clear summary report with next steps
