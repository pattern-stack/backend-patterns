# /tree-init Command

Initialize Claude-managed worktrees for parallel development.

## Usage
```
/tree-init [TICKET-IDS...]
```

## Examples
```
/tree-init PTS-4 PTS-8 BE-13 BE-14 BE-15
```

## What it does
1. Creates worktrees in `/claude-trees/` for each ticket
2. Sets up branches named `feature/[ticket-id]`
3. Creates context files in `.claude/trees/[ticket-id]/`
4. Updates `.claude/trees/active.json`
5. Assigns appropriate agents based on ticket type
6. Fetches Linear ticket details and prepares context

## Agent Assignment Logic
- `PTS-*` tickets → pattern-stack-developer
- `BE-*` tickets → backend specialist agents
- CI/CD related → cicd-infrastructure-developer
- Testing related → test-orchestrator
- Docs related → documentation-strategist

## Implementation Steps

### Step 1: Parse Arguments
Extract ticket IDs from the command arguments.

### Step 2: Validate Tickets
For each ticket ID:
- Fetch ticket details from Linear
- Verify ticket exists and is actionable
- Check for existing worktrees

### Step 3: Create Worktrees
For each valid ticket:
```bash
# Create branch name
branch_name="feature/${ticket_id_lower}"

# Create worktree
git worktree add "claude-trees/${ticket_id_lower}" -b "$branch_name"
```

### Step 4: Setup Context
For each worktree, create:

#### `.claude/trees/${ticket_id}/context.md`
```markdown
# ${TICKET_ID} Context

## Ticket Summary
${ticket.title}

## Description
${ticket.description}

## Acceptance Criteria
${ticket.acceptanceCriteria}

## Current Status
- Created: ${timestamp}
- Worktree: claude-trees/${ticket_id_lower}
- Branch: ${branch_name}

## Dependencies
${list_dependencies}

## Agent Assignment
${assigned_agent}
```

#### `.claude/trees/${ticket_id}/agent.json`
```json
{
  "agent": "${agent_type}",
  "ticket_id": "${ticket_id}",
  "created": "${timestamp}",
  "config": {
    "focus_areas": [],
    "constraints": []
  }
}
```

#### `.claude/trees/${ticket_id}/progress.md`
```markdown
# ${TICKET_ID} Progress

## Status: Not Started

## Tasks
- [ ] Initial implementation
- [ ] Write tests
- [ ] Documentation
- [ ] Code review

## Notes
_Progress updates will be added here_
```

### Step 5: Update active.json
Add entries to claude_managed array:
```json
{
  "name": "${ticket_id_lower}",
  "branch": "${branch_name}",
  "ticket": "${ticket_id}",
  "status": "initialized",
  "agent": "${agent_type}",
  "created": "${timestamp}",
  "last_update": "${timestamp}",
  "location": "claude-trees/${ticket_id_lower}"
}
```

### Step 6: Deploy Agents
For each initialized worktree:
1. Launch the assigned agent
2. Provide ticket context
3. Set working directory to the worktree
4. Begin implementation

### Step 7: Summary Report
Show user:
- Successfully created worktrees
- Assigned agents
- Any errors or skipped tickets
- Next steps

## Created Structure
```
claude-trees/
├── pts-4-cicd/
├── pts-8-testing/
└── be-13-atoms-data/

.claude/trees/
├── pts-4-cicd/
│   ├── context.md
│   ├── progress.md
│   └── agent.json
└── active.json (updated)
```
