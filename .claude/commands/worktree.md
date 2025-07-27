# Worktree Management Command

Manage git worktrees for working on multiple Linear tickets simultaneously.

## Usage

When the user invokes `/worktree` with arguments, parse the command and execute the appropriate worktree manager function.

### Commands:

1. **Create a new worktree**:
   - `/worktree HOOP-92` - Create worktree for ticket HOOP-92
   - `/worktree 92` - Create worktree for ticket HOOP-92 (auto-prefixes)
   - `/worktree HOOP-92 "API authentication"` - Create with description

2. **List worktrees**:
   - `/worktree list` - Show all active worktrees
   - `/worktree` - Same as list (when no args)

3. **Remove a worktree**:
   - `/worktree remove HOOP-92` - Remove specific worktree
   - `/worktree rm 92` - Short form

4. **Clean old worktrees**:
   - `/worktree clean` - Remove worktrees older than 7 days
   - `/worktree clean --dry-run` - Preview what would be removed

5. **Show status**:
   - `/worktree status` - Show detailed system status

## Implementation

When this command is invoked:

1. Parse the arguments to determine the action
2. Change to the Fantasy project root directory
3. Execute the appropriate worktree-manager.sh command
4. For create commands:
   - If ticket details needed, fetch from Linear API
   - Show the created worktree path
   - Offer to change to the new directory
5. Provide clear feedback on the operation

## Examples

```bash
# User: /worktree 92
# Action: Run ./scripts/worktree-manager.sh create 92
# Response: Created worktree for HOOP-92 at /Users/doug/Dug/projects/Fantasy-worktrees/hoop-92-work

# User: /worktree HOOP-93 "player facade implementation"  
# Action: Run ./scripts/worktree-manager.sh create HOOP-93 "player facade implementation"
# Response: Created worktree at /Users/doug/Dug/projects/Fantasy-worktrees/hoop-93-player-facade

# User: /worktree list
# Action: Run ./scripts/worktree-manager.sh list
# Response: Show formatted list of active worktrees
```

## Integration with Linear

When creating a worktree, optionally:
1. Use mcp__linear__get_issue to fetch ticket details
2. Extract ticket title for branch description
3. Show ticket summary to confirm correct ticket

## Error Handling

- If max worktrees reached, suggest cleaning old ones
- If worktree exists, offer to switch to it
- If uncommitted changes prevent removal, guide user to commit/stash

## Quick Switch Feature

If user provides a ticket that already has a worktree:
- Detect this and offer to switch (cd) to that worktree
- Update the last accessed time
- Show current status of that worktree

## Working with Created Worktrees

After creating worktrees, inform the user of their options for working with them:

### Option 1: Parallel Delegation (Recommended for coordinated work)
```bash
# From main repo
cd /Users/doug/Dug/projects/Fantasy-worktrees/
code .  # Opens all worktrees in one workspace
# User can then: "Claude, delegate fixing tests in pr-117-work and pr-115-work"
```
**Best for:** Coordinated changes across multiple PRs, consistent fixes, seeing relationships

### Option 2: Independent Agents (Good for isolated work)
```bash
# Terminal 1
cd /Users/doug/Dug/projects/Fantasy-worktrees/pr-117-work
code .
# User can then: "Claude, fix the organism layer tests"

# Terminal 2  
cd /Users/doug/Dug/projects/Fantasy-worktrees/pr-115-work
code .
# User can then: "Claude, fix the molecules pagination tests"
```
**Best for:** Isolated changes, truly parallel work, no context switching

### Option 3: Hybrid - Main Coordinator + Delegates
User stays in main repo with current agent as coordinator who:
1. Analyzes what needs fixing in each worktree
2. Creates a unified plan
3. Delegates specific tasks to subagents
4. Monitors progress and ensures consistency

**Best for:** Complex multi-PR work, maintaining overview, ensuring consistency

### Setting Up PR Branches in Worktrees

When creating worktrees for existing PRs:
1. Create the worktree with a simple name (e.g., `pr-117`)
2. Inform user they need to fetch and checkout the PR branch:
   ```bash
   # From within the worktree directory
   git fetch origin <pr-branch-name>
   git checkout <pr-branch-name>
   ```
3. Note: Due to security constraints, Claude cannot cd into worktree directories directly
4. User must navigate to worktree directories themselves or use git -C commands

### Worktree Location Note

Worktrees are created adjacent to the main repo (not within it):
- This is standard Git practice
- Prevents .git directory nesting issues  
- Allows clean separation and easy cleanup
- Better IDE support