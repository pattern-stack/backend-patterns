# Spin Up Worktrees Workflow

This workflow creates multiple git worktrees for parallel development and provides copy-pastable commands to launch Claude agents in each worktree.

## Usage
```
/spin-up-worktrees <project> <count>
```

Example: `/spin-up-worktrees Backend 3`

## Arguments
- `project`: The project to work in (Backend, Frontend, Infrastructure, Docs)
- `count`: Number of parallel worktrees to create (typically 2-4)

## What This Workflow Does

1. **Creates a worktree structure** for the specified project:
   - Main worktree: `/<project>/main`
   - Feature worktrees: `/<project>/worktrees/feature-1`, `/<project>/worktrees/feature-2`, etc.

2. **Sets up each worktree** with:
   - A dedicated feature branch
   - Proper git configuration
   - CLAUDE.md file for context

3. **Generates launch commands** for:
   - Each feature worktree (for parallel agents)
   - The main worktree (for you and the user)

4. **Provides a PR review workflow** where:
   - Feature agents work in their branches
   - You and the user review PRs from the main branch

## Workflow Steps

### 1. Validate Project
First, I'll verify the project exists and has a git repository:
- Check if the project directory exists
- Verify it's a git repository
- Ensure we're on the main branch

### 2. Create Worktree Structure
```bash
# Create worktrees directory if needed
mkdir -p <project>/worktrees

# Main is already at <project>/main
# Create feature worktrees
cd <project>/main
git worktree add ../worktrees/feature-1 -b feature/<ticket>-<description>
git worktree add ../worktrees/feature-2 -b feature/<ticket>-<description>
# ... repeat for requested count
```

### 3. Setup Each Worktree
For each worktree:
- Copy CLAUDE.md from the root project
- Create a .claude/ directory if needed
- Add worktree-specific context

### 4. Generate Launch Commands
Provide copy-pastable commands:

```bash
# Terminal 1 - Main branch (for PR reviews)
cd /Users/doug/Dug/projects/PodPal/<project>/main && claude

# Terminal 2 - Feature 1
cd /Users/doug/Dug/projects/PodPal/<project>/worktrees/feature-1 && claude

# Terminal 3 - Feature 2
cd /Users/doug/Dug/projects/PodPal/<project>/worktrees/feature-2 && claude

# Terminal 4 - Feature 3
cd /Users/doug/Dug/projects/PodPal/<project>/worktrees/feature-3 && claude
```

### 5. Provide Workflow Instructions
After setup, I'll explain:
- How to assign work to each agent
- How to create PRs from feature branches
- How to review PRs in the main worktree
- How to clean up worktrees when done

## Example Session

```
User: /spin-up-worktrees Backend 3

Claude: I'll create 3 parallel worktrees for the Backend project...

[Creates worktree structure]

Here are your launch commands:

**Terminal 1 - Main Branch (PR Reviews):**
```bash
cd /Users/doug/Dug/projects/PodPal/Backend/main && claude
```

**Terminal 2 - Feature 1:**
```bash
cd /Users/doug/Dug/projects/PodPal/Backend/worktrees/feature-1 && claude
```

**Terminal 3 - Feature 2:**
```bash
cd /Users/doug/Dug/projects/PodPal/Backend/worktrees/feature-2 && claude
```

**Terminal 4 - Feature 3:**
```bash
cd /Users/doug/Dug/projects/PodPal/Backend/worktrees/feature-3 && claude
```

## Workflow:
1. Launch each command in a separate terminal
2. In Terminal 1 (main), work with me to coordinate and review PRs
3. In Terminals 2-4, assign specific features to each agent
4. Agents will create PRs when features are complete
5. We'll review and merge PRs together in Terminal 1
```

## Cleanup
When done with worktrees:
```bash
# Remove a worktree (from within main directory)
cd /Users/doug/Dug/projects/PodPal/<project>/main
git worktree remove ../worktrees/feature-1

# List all worktrees
git worktree list

# Prune stale worktree information
git worktree prune
```