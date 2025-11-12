---
description: Parallel epic implementation using isolated worktrees and concurrent agents
argument-hint: <epic-issue-id>
allowed-tools:
  - Read
  - Skill
  - SlashCommand
  - TodoWrite
  - AskUserQuestion
  - Task
  - Bash
  - Grep
  - Glob
---

# Implement Epic with Parallel Worktrees

Orchestrates parallel implementation of epic sub-issues using isolated git worktrees and concurrent subagents.

**📚 Documentation**: For detailed explanation, troubleshooting, and adaptations, see:
- `docs/workflows/PARALLEL-EPIC-IMPLEMENTATION.md` - Complete workflow guide
- `docs/workflows/PARALLEL-EPIC-QUICK-REFERENCE.md` - Quick reference
- `docs/workflows/WHY-BE-128-WAS-SO-SMOOTH.md` - Process analysis

**⚠️ Note**: This command contains the executable workflow for Claude. The docs above are reference material for humans.

## Purpose

Advanced parallel workflow:
1. Fetch epic + children from Linear
2. Generate strategies for all children (batch)
3. Human reviews + approves in Linear (async)
4. Generate detailed specs for approved issues
5. **Create isolated worktrees for each issue**
6. **Launch parallel agents** to implement in each worktree
7. Collect results and validate quality
8. Create PRs from all worktrees

**Key Difference:** Uses git worktrees + parallel Task agents instead of sequential implementation.

## Usage

```bash
# Full workflow with parallel worktree-based implementation
/full-workflow:implement-epic-parallel-worktrees DEAL-2
```

## Variables

- `$1`: Epic issue ID (e.g., DEAL-2)

## Prerequisites

Epic must already exist in Linear with child issues. If not:
```bash
/plan:1-decompose "feature description"
/plan:2-create issue-plan-*.yaml
# Then run this command with EPIC-ID
```

## Instructions

### Step 1: Setup Todo Tracking

```markdown
Use TodoWrite to create todos:
1. Fetch epic and children from Linear
2. Generate strategies for all children
3. Wait for human approval
4. Generate specs for approved issues
5. Create worktrees for parallel implementation
6. Launch parallel agents for each issue
7. Monitor agent progress
8. Collect results and create PRs
9. Validate final quality
```

---

### Step 2: Fetch Epic and Children

```markdown
Mark todo 1 as in_progress

Use task-patterns skill:
- Fetch epic $1
- List all children of $1

Extract for each child:
- Issue ID
- Title
- Current status
- Labels (stack, type, layer)
- Description/requirements

Store as CHILDREN array

Mark todo 1 as completed
```

**Display:**
```
Epic: DEAL-2 - {title}
Children ({count}):
  DEAL-3: {title} (Refinement)
  DEAL-4: {title} (Refinement)
  ...
```

**If no children:** Exit with error → use /plan:1-decompose + /plan:2-create first

---

### Step 3: Generate Strategies (Batch)

```markdown
Mark todo 2 as in_progress

For each child in CHILDREN:
  Use SlashCommand: /analyze-implementation CHILD_ID

  (This runs plan/3-strategy.md which:
   - Auto-fixes missing data
   - Analyzes codebase
   - Posts strategy to Linear
   - Adds awaiting-strategy-review label)

Run in parallel where possible

Mark todo 2 as completed
```

**Display after all strategies generated:**
```
✅ Strategies posted for {count} issues

Review in Linear:
- DEAL-3: https://linear.app/.../DEAL-3
  Complexity: Medium (4-5 hrs)
- DEAL-4: https://linear.app/.../DEAL-4
  Complexity: Low (2-3 hrs)

Total estimate: {sum} hours
```

---

### Step 4: Human Approval Gate

```markdown
Mark todo 3 as in_progress

Display:
"Review strategies in Linear. When satisfied:
 - Add label state:strategy-approved to issues you want to implement
 - Or skip issues by leaving them without approval

Continue when ready? [Y/n]"

If user not ready:
  exit 0 (can re-run this command later)

When user continues:
  Fetch all children again
  Filter to APPROVED = those with state:strategy-approved label

  Display:
  "Approved issues: DEAL-3, DEAL-4 ({count} of {total})"

  If APPROVED is empty:
    "No issues approved yet. Exiting."
    exit 0

Mark todo 3 as completed
```

---

### Step 5: Generate Detailed Specs

```markdown
Mark todo 4 as in_progress

For each issue in APPROVED:
  Use SlashCommand: /implement:1-spec ISSUE_ID

  (This runs implement/1-spec.md which:
   - Verifies state:strategy-approved label
   - Deep codebase analysis
   - Generates detailed spec file
   - Creates spec PR
   - Updates to Ready status)

Run sequentially (each spec builds on codebase context)

Mark todo 4 as completed
```

**Display specs:**
```
✅ Specs generated ({count}):
- DEAL-3: application/backend/specs/issue-DEAL-3-*.md
- DEAL-4: application/backend/specs/issue-DEAL-4-*.md
```

---

### Step 6: Create Worktrees for Parallel Implementation

```markdown
Mark todo 5 as in_progress

For each issue in APPROVED:
  Extract branch name from issue:
    - Fetch branch from Linear or construct: feature/ISSUE_ID-{slug}
    - Store in WORKTREES map: {ISSUE_ID: branch_name}

  Use worktree-manager-skill to create worktree:
    - Invoke: Skill(worktree-manager-skill)
    - This skill will handle worktree creation with isolated config

  Display progress:
    "Created worktree for ISSUE_ID: trees/{branch_name}"

Mark todo 5 as completed
```

**Display worktrees:**
```
✅ Worktrees created ({count}):
- DEAL-3: trees/feature/DEAL-3-user-service
- DEAL-4: trees/feature/DEAL-4-account-service

Each worktree has isolated:
- Git branch
- Environment config
- Port configuration (if applicable)
```

---

### Step 7: Launch Parallel Implementation Agents

```markdown
Mark todo 6 as in_progress

For each issue in APPROVED:
  Prepare agent task prompt with context:
    - Issue ID, title, description
    - Worktree path: trees/{branch_name}
    - Spec file path
    - Expected deliverables

  Launch Task agent with subagent_type="general-purpose":
    prompt = """
    You are implementing issue {ISSUE_ID} in an isolated git worktree.

    ## Context
    - Issue: {ISSUE_ID} - {title}
    - Worktree: trees/{branch_name}
    - Spec: {spec_path}
    - Base branch: main

    ## Your Task
    1. Change directory to the worktree: cd trees/{branch_name}
    2. Read the implementation spec at {spec_path}
    3. Implement the feature following TDD approach:
       - Write tests first
       - Implement to pass tests
       - Refactor as needed
    4. Run quality gates using quality-gates skill:
       - Format, lint, typecheck, tests
       - Fix any issues that arise
    5. Commit changes using git-workflow skill
    6. Create pull request using /git:pr {ISSUE_ID} "{title}"
    7. Report back with:
       - PR number and URL
       - Test results summary
       - Any issues encountered
       - Final quality gate status

    ## Important Notes
    - You are in an isolated worktree - changes won't affect main repo
    - Use git-workflow skill for all commits
    - Use quality-gates skill for validation
    - Return comprehensive results in your final report

    ## Expected Return Format
    Return a structured report:
    - PR URL: {url}
    - PR Number: #{num}
    - Tests: {passed}/{total} passed
    - Quality Gates: ✅ All passing / ❌ {failures}
    - Issues: {list any problems}
    - Status: ✅ Ready for review / ❌ Needs attention
    """

  Store agent ID for tracking: AGENTS[ISSUE_ID] = agent_id

  Display:
    "🚀 Launched agent for ISSUE_ID in trees/{branch_name}"

Launch ALL agents in a SINGLE message with multiple Task calls

Mark todo 6 as completed
```

**Display launch summary:**
```
🚀 Launched {count} parallel implementation agents:
- DEAL-3: Agent implementing user service in trees/feature/DEAL-3-user-service
- DEAL-4: Agent implementing account service in trees/feature/DEAL-4-account-service

Agents are working in parallel...
```

---

### Step 8: Monitor Agent Progress

```markdown
Mark todo 7 as in_progress

Wait for all agents to complete.

The Task agents will return their results when done.

For each completed agent:
  Parse the return report
  Extract:
    - PR number and URL
    - Test results
    - Quality gate status
    - Any issues/errors

  Store in RESULTS[ISSUE_ID]

  Display progress:
    "✅ ISSUE_ID completed: PR #{num}"

Mark todo 7 as completed
```

**Display as agents complete:**
```
Agent Progress:
✅ DEAL-3: Completed → PR #45
🔄 DEAL-4: In progress...

✅ DEAL-4: Completed → PR #46
```

---

### Step 9: Collect Results and Create Summary

```markdown
Mark todo 8 as in_progress

Analyze all RESULTS:
- Count successful implementations
- Count failures
- Aggregate test results
- Check quality gate status

For each result:
  Update Linear issue status to "In Review"
  Add comment with PR link and summary

Mark todo 8 as completed
```

---

### Step 10: Final Quality Validation

```markdown
Mark todo 9 as in_progress

IMPORTANT: Quality gates already ran in each worktree.
This step validates no conflicts or issues in main repo.

Switch back to main worktree:
  cd /Users/dug/Projects/pattern-stack/sales-patterns

Run final validation:
  Use Bash: git fetch origin
  For each PR branch:
    Check for conflicts with main
    Display any issues

Mark todo 9 as completed
```

---

### Step 11: Final Report

```markdown
Display comprehensive report:

═══════════════════════════════════════════════════
  🎉 Epic {EPIC_ID} Parallel Implementation Complete
═══════════════════════════════════════════════════

📊 Summary:
- Implemented: {success_count}/{total} issues
- Total time: ~{total_time} (parallel execution)
- All agents completed independently

✅ Successfully Implemented:
  ✅ DEAL-3: {title}
     PR #45: {pr_url}
     Tests: 15/15 passed
     Quality: ✅ All gates passing

  ✅ DEAL-4: {title}
     PR #46: {pr_url}
     Tests: 12/12 passed
     Quality: ✅ All gates passing

{If any failures:}
❌ Failed Implementations:
  ❌ DEAL-5: {title}
     Error: {error_message}
     Worktree: trees/feature/DEAL-5-*
     Action: Review manually

📋 Next Steps:
1. Review PRs in GitHub
2. Run CI checks
3. Merge when approved
4. Clean up worktrees: /list_worktrees then /remove_worktree for each
5. Mark epic as Done in Linear

🌳 Worktrees (still active):
- trees/feature/DEAL-3-user-service
- trees/feature/DEAL-4-account-service

To clean up: Use worktree-manager-skill with /remove_worktree <branch>

═══════════════════════════════════════════════════
```

---

## Key Differences from Sequential Workflow

| Aspect | Sequential | Parallel Worktrees |
|--------|-----------|-------------------|
| **Isolation** | Same repo | Separate worktrees |
| **Concurrency** | One at a time | All at once |
| **Conflicts** | Avoided by order | Impossible (isolated) |
| **Speed** | n × time | ~1 × time |
| **Agents** | One (you) | Multiple (Task agents) |
| **Cleanup** | Merge branches | Remove worktrees + merge |

## Command Flow Reference

```
1. /analyze-implementation (for each child)
   ↓ posts strategy to Linear

2. [HUMAN REVIEWS + APPROVES]
   ↓ adds state:strategy-approved label

3. /implement:1-spec (for each approved)
   ↓ generates detailed spec

4. worktree-manager-skill
   ↓ creates isolated worktree for each issue

5. Task(general-purpose) × N (PARALLEL)
   ↓ each agent in own worktree:
   ↓   - implements from spec
   ↓   - runs TDD workflow
   ↓   - runs quality gates
   ↓   - creates PR
   ↓   - reports results

6. Aggregate results
   ↓ update Linear issues
   ↓ final validation
   ↓ comprehensive report
```

## Error Handling

**If agent fails:**
- Other agents continue (isolation)
- Failed worktree preserved for debugging
- User can manually fix and resume

**If worktree creation fails:**
- Skip that issue
- Continue with others
- Report failure in final summary

**If PR creation fails:**
- Implementation still in worktree
- User can manually create PR
- Or re-run agent for that issue

## Cleanup

After merging PRs:
```bash
/list_worktrees
/remove_worktree feature/DEAL-3-user-service
/remove_worktree feature/DEAL-4-account-service
```

Or use worktree-manager-skill to clean up all at once.
