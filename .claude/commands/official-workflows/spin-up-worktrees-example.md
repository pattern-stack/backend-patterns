# Example: /spin-up-worktrees Backend 3

Here's what you'll see when running `/spin-up-worktrees Backend 3`:

---

I'll create 3 parallel worktrees for the Backend project. Setting up the worktree structure now...

✅ Created worktree structure:
- Backend-worktrees/main (main branch)
- Backend-worktrees/feature-1 (feature/back-xx-description-1)
- Backend-worktrees/feature-2 (feature/back-xx-description-2)
- Backend-worktrees/feature-3 (feature/back-xx-description-3)

## 🚀 Launch Commands

Copy and paste each command into a separate terminal:

**Terminal 1 - Main Branch (PR Reviews with Doug):**
```bash
cd /Users/doug/Dug/projects/PodPal/Backend-worktrees/main && claude
```

**Terminal 2 - Feature 1:**
```bash
cd /Users/doug/Dug/projects/PodPal/Backend-worktrees/feature-1 && claude
```

**Terminal 3 - Feature 2:**
```bash
cd /Users/doug/Dug/projects/PodPal/Backend-worktrees/feature-2 && claude
```

**Terminal 4 - Feature 3:**
```bash
cd /Users/doug/Dug/projects/PodPal/Backend-worktrees/feature-3 && claude
```

## 📋 Workflow Instructions

1. **Terminal 1 (Main)**: This is where you and I will:
   - Coordinate work distribution
   - Review incoming PRs
   - Merge approved changes
   - Monitor overall progress

2. **Terminals 2-4 (Features)**: Each agent will:
   - Work on assigned Linear tickets
   - Create feature implementations
   - Submit PRs when complete
   - Stay in their isolated worktree

3. **Assignment Example**:
   ```
   Terminal 2: "Work on BACK-18: Implement Podcast domain object"
   Terminal 3: "Work on BACK-19: Create EditProfile feature"
   Terminal 4: "Work on BACK-20: Set up authentication atoms"
   ```

4. **PR Review Process**:
   - Agents create PRs from their feature branches
   - We review PRs together in Terminal 1
   - Use `gh pr list` to see pending PRs
   - Use `gh pr view <number>` to review
   - Use `gh pr merge <number>` when approved

## 🧹 Cleanup

When done with a worktree:
```bash
# Remove specific worktree
git worktree remove ../feature-1

# Or remove all feature worktrees
git worktree list | grep feature | awk '{print $1}' | xargs -I {} git worktree remove {}
```