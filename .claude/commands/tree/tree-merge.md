# /tree-merge Command

Coordinate merging of completed worktrees back to main branch.

## Usage
```
/tree-merge [options] [TICKET-IDS...]
```

## Options
- `--review-first` - Run review agents before merging
- `--dry-run` - Show merge plan without executing
- `--squash` - Squash commits during merge
- `--order` - Specify custom merge order

## What it does
1. Identifies completed worktrees ready for merge
2. Checks for conflicts and dependencies
3. Runs review agents if requested
4. Determines optimal merge order
5. Executes merges with proper commit messages
6. Updates Linear tickets
7. Cleans up merged worktrees

## Implementation Steps

### Step 1: Identify Merge Candidates
From `.claude/trees/active.json`, find worktrees with:
- Status: `review` or `completed`
- No blocking dependencies
- Clean git status

### Step 2: Dependency Analysis
Build dependency graph:
```python
dependencies = {
  "PTS-8": ["PTS-4"],  # Testing depends on CI/CD
  "BE-14": ["BE-13"],  # Security depends on data layer
}
```

### Step 3: Review Phase (if --review-first)
For each candidate:
1. Deploy code review agent
2. Run linting and type checking
3. Verify tests pass
4. Check documentation completeness
5. Generate review report

### Step 4: Conflict Detection
For each worktree:
```bash
git checkout main
git pull origin main
git merge --no-commit --no-ff ${branch}
# Check for conflicts
git merge --abort
```

### Step 5: Determine Merge Order
Use topological sort based on:
- Dependencies
- Conflict likelihood
- Feature priority

### Step 6: Execute Merges
For each worktree in order:
```bash
# Update main
git checkout main
git pull origin main

# Merge feature branch
git merge ${branch} -m "feat(${ticket}): ${description}

Merge ${ticket} implementation from Claude-managed worktree

Co-authored-by: ${agent} <claude@anthropic.com>"

# Push to remote
git push origin main
```

### Step 7: Update Linear
For each merged ticket:
- Move to "Done" state
- Add comment with merge details
- Link to merge commit

### Step 8: Cleanup
For each merged worktree:
```bash
# Remove worktree
git worktree remove ${worktree_path}

# Delete local branch
git branch -d ${branch}

# Delete remote branch
git push origin --delete ${branch}
```

### Step 9: Update active.json
- Move entries from `claude_managed` to completed section
- Update timestamps
- Archive context files

## Example Output
```
=== MERGE PLAN ===

Analyzing 3 completed worktrees...

Dependencies resolved:
  PTS-4 (no dependencies)
  PTS-8 (depends on PTS-4)
  BE-13 (no dependencies)

Merge order:
  1. PTS-4 - CI/CD Infrastructure
  2. BE-13 - Atoms Data Layer
  3. PTS-8 - Testing Infrastructure

=== REVIEW PHASE ===

Running review agents...
  ✅ PTS-4: All checks passed
  ⚠️  BE-13: 2 linting warnings (non-blocking)
  ✅ PTS-8: All checks passed

=== MERGE EXECUTION ===

Merging PTS-4...
  ✅ Merged to main (commit: abc123)
  ✅ Linear ticket updated
  ✅ Worktree cleaned up

Merging BE-13...
  ✅ Merged to main (commit: def456)
  ✅ Linear ticket updated
  ✅ Worktree cleaned up

Merging PTS-8...
  ✅ Merged to main (commit: ghi789)
  ✅ Linear ticket updated
  ✅ Worktree cleaned up

=== SUMMARY ===
Successfully merged 3 worktrees
All Linear tickets updated
Cleanup complete
```

## Merge Strategies

### Fast-Forward Merge
- Used when branch is ahead of main
- Preserves linear history

### Squash Merge
- Combines all commits into one
- Cleaner history for feature branches

### Standard Merge
- Preserves full commit history
- Shows development timeline

## Error Handling
- Conflicts: Pause and request manual resolution
- Test failures: Block merge and report
- Linear sync issues: Retry with exponential backoff
- Dependency violations: Refuse merge and explain
