# Parallel Epic Implementation - Quick Reference

**For detailed documentation**: See `PARALLEL-EPIC-IMPLEMENTATION.md`

## One-Command Workflow

```bash
# If using the slash command (mostly automated):
/implement-epic-parallel-worktrees {EPIC-ID}
```

## Manual Workflow (5 Phases)

### Phase 1: Parallel Implementation (~10-15 min)

```bash
# 1. Create worktrees
git worktree add trees/feature/{ISSUE-ID}-{slug} -b feature/{ISSUE-ID}-{slug}
# Repeat for each issue

# 2. Launch agents (ALL IN ONE MESSAGE)
# Use pattern-stack-developer agent
# Point each to its worktree

# 3. Wait for results
# Each agent creates PR and reports results
```

### Phase 2: Parallel Review (~5-10 min)

```bash
# 1. Launch review agents (ALL IN ONE MESSAGE)
# Each reviews one issue and posts to Linear

# 2. Verify all approved
# Check Linear for review comments
```

### Phase 3: Consolidation (~5-10 min)

```bash
# 1. Create epic branch
git checkout -b feature/{EPIC-ID}-{slug} main

# 2. Merge in dependency order (NOT issue order!)
git merge --no-ff feature/{FOUNDATION-ISSUE} -m "merge: {FOUNDATION}"
git merge --no-ff feature/{DEPENDENT-ISSUE} -m "merge: {DEPENDENT}"
# ... continue in order

# 3. Resolve conflicts (usually stubs → real code)
git checkout --ours {file}  # Keep real implementation
git add {file}
git commit

# 4. Run quality gates
make format
make lint
make typecheck
make test-fast  # or pytest specific modules

# 5. Create epic PR
git push -u origin feature/{EPIC-ID}-{slug}
gh pr create --title "feat: {Title} ({EPIC-ID})" --body "..."

# 6. Post to Linear
LOG_LEVEL=info tp comment {EPIC-ID} "Epic PR: #{number}"
```

### Phase 4: Epic Review (~10-15 min)

```bash
# 1. Launch comprehensive review agent
# Reviews entire epic PR
# Posts to GitHub PR and Linear

# 2. Verify approved
# Check GitHub PR for review
# Check Linear for summary
```

### Phase 5: Merge & Cleanup (~5 min)

```bash
# 1. Merge epic PR
gh pr merge {EPIC-PR} --merge

# Result: ALL PRs auto-merged by GitHub! 🎉

# 2. Update Linear
LOG_LEVEL=info tp update {EPIC-ID} --status "Done"
for issue in {ISSUE-IDs}; do
  LOG_LEVEL=info tp update $issue --status "Done"
done

# 3. Clean up worktrees
git worktree remove trees/feature/{ISSUE-ID}-{slug}
# Repeat for each

# 4. Return to main
git checkout main
git pull origin main
```

## Critical Success Factors

### ✅ Do This
- Launch all agents in SINGLE message (parallel execution)
- Merge in dependency order, not issue number order
- Use `--no-ff` for merge commits (preserves history)
- Run quality gates on combined code
- Resolve conflicts with `git checkout --ours` for real implementations
- Trust automation, verify summaries

### ❌ Avoid This
- Launching agents sequentially (loses parallelism)
- Merging in random order (causes conflicts)
- Skipping quality gates on epic branch
- Manually resolving every detail (trust agents)
- Forgetting to create epic PR (don't merge individuals)

## When Things Go Wrong

### Agent Fails
```bash
# Fix manually in that worktree
cd trees/feature/{ISSUE-ID}-{slug}
# Make fixes
make test
git commit -am "fix: {description}"
git push
gh pr create
```

### Merge Conflict
```bash
# View conflict
git status

# For stubs → real code:
git checkout --ours {file}
git add {file}
git commit

# For complex conflicts:
# Manually resolve
git add {file}
git commit
```

### Quality Gates Fail
```bash
# Fix in epic branch (not worktrees!)
# Make fixes
make format
make lint
make typecheck
git commit -am "fix: quality gates"
git push
```

## Decision Checklist

Before starting, verify:
- [ ] Epic has 4-8 sub-issues
- [ ] Each issue is 1-6 hours work
- [ ] Specs exist with acceptance criteria
- [ ] Issues are independent OR dependencies clear
- [ ] Architectural boundaries are clean
- [ ] Not a complex debugging scenario
- [ ] Not a security-critical implementation

If all checked, proceed with parallel workflow!

## Time Estimates (6 Issues)

- **Phase 1** (Implementation): 10-15 minutes
- **Phase 2** (Review): 5-10 minutes
- **Phase 3** (Consolidation): 5-10 minutes
- **Phase 4** (Epic Review): 10-15 minutes
- **Phase 5** (Merge & Cleanup): 5 minutes

**Total**: ~35-55 minutes

**Sequential Equivalent**: 40-50 hours

**Speedup**: 80-150x

## BE-128 Actual Results

- **Scope**: 6 issues, 3,046 lines
- **Time**: 35 minutes
- **Quality**: 100% acceptance criteria
- **Issues**: 0 critical
- **Tests**: 96 passing, 100% coverage
- **PRs**: 7 created, all merged
- **Efficiency**: ~1,721 lines/hour

## GitHub's Smart Merge Behavior

When you merge the epic PR:
- ✅ GitHub detects individual PR commits are in main
- ✅ Automatically marks individual PRs as merged
- ✅ All PRs share same merge commit
- ✅ Clean history with all local merges preserved

**You don't need to close individual PRs!** GitHub handles it.

## Quick Tips

1. **Worktree Names**: Use descriptive slugs, not just issue IDs
2. **Merge Messages**: Clear descriptions help future debugging
3. **Conflict Resolution**: `--ours` for real code, manual for complex
4. **Quality Gates**: Always run on epic branch before PR
5. **Review Trust**: Read summaries, not every line of code
6. **Epic PR Body**: Comprehensive description aids future reference
7. **Linear Updates**: Keep issues in sync with PR status
8. **Cleanup**: Remove worktrees to free disk space
9. **Celebrate**: Acknowledge the efficiency gains!
10. **Iterate**: Refine process each time

---

**Need more details?** See `PARALLEL-EPIC-IMPLEMENTATION.md`

**Questions?** Check troubleshooting section in main doc

**Status**: Production-Validated ✅
