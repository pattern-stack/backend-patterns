# /tree-status Command

Check the status of all active worktrees and their progress.

## Usage
```
/tree-status [options]
```

## Options
- `--verbose` - Show detailed progress for each tree
- `--claude` - Show only Claude-managed trees
- `--human` - Show only human-managed trees

## What it shows
1. All active worktrees (location, branch, status)
2. Assigned agents and their last activity
3. Linear ticket status synchronization
4. Git status for each worktree
5. Progress summary from progress.md files
6. Any blocking issues or dependencies

## Implementation Steps

### Step 1: Read active.json
Load the current state of all worktrees from `.claude/trees/active.json`

### Step 2: Gather Git Status
For each worktree:
```bash
cd ${worktree_location}
git status --porcelain
git log -1 --format="%h %s"
```

### Step 3: Read Progress Files
For Claude-managed trees, read:
- `.claude/trees/${ticket_id}/progress.md`
- `.claude/trees/${ticket_id}/agent.json`

### Step 4: Fetch Linear Status
For each ticket, query Linear API to get:
- Current status
- Assignee
- Recent updates

### Step 5: Format Output
Display in a structured format with emoji indicators:
- 📁 Directory/worktree
- ✅ Completed
- 🚧 In progress
- 🚫 Blocked
- ⏸️ Paused

## Example Output
```
=== CLAUDE-MANAGED WORKTREES ===

📁 pts-4-cicd (feature/pts-4-cicd)
   Location: claude-trees/pts-4-cicd
   Agent: cicd-infrastructure-developer
   Status: in_progress
   Linear: PTS-4 - In Progress
   Git: 3 files modified, 2 untracked
   Progress: 60% - Implementing GitHub Actions
   Last Update: 2 hours ago

📁 pts-8-testing (feature/pts-8-testing)
   Location: claude-trees/pts-8-testing
   Agent: test-orchestrator
   Status: blocked
   Linear: PTS-8 - In Progress
   Git: Clean
   Progress: 30% - Blocked on PTS-4 completion
   Last Update: 1 hour ago

=== HUMAN-MANAGED WORKTREES ===

📁 main (feature/pts-4-cicd-infrastructure-setup)
   Location: /Users/dug/Projects/pattern-stack/backend-patterns
   Status: active
   Git: 5 files modified

=== SUMMARY ===
Total: 3 worktrees (2 Claude, 1 Human)
Active: 2, Blocked: 1
```

## Status Indicators
- **initialized**: Worktree created but work not started
- **in_progress**: Active development
- **blocked**: Waiting on dependency or external factor
- **review**: Code complete, awaiting review
- **completed**: Work finished and merged
- **paused**: Temporarily halted
