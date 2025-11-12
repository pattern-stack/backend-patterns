# Parallel Epic Implementation Workflow

**Status**: ✅ Production-Validated (BE-128: 6 issues, 3,046 lines, ~35 minutes)

## Overview

This workflow enables parallel implementation of epic sub-issues using isolated git worktrees and concurrent AI agents, delivering 80-150x speed improvements over sequential implementation.

## When To Use This Workflow

### ✅ Good Fit (Like BE-128)
- Epic has 4-8 well-defined sub-issues
- Each sub-issue is small (1-6 hours of work)
- Issues are independent or have clear dependencies
- Specs already exist with acceptance criteria
- New code (greenfield) or isolated refactoring
- Clean architectural boundaries

### ⚠️ Proceed with Caution
- Complex business logic requiring deep understanding
- Database migrations or schema changes
- Legacy code refactoring with unknown dependencies
- Cross-cutting concerns affecting many files
- Security-sensitive implementations

### ❌ Not Recommended
- Single large issue (no parallelism benefit)
- Highly interdependent changes
- Exploratory work without clear specs
- Complex debugging scenarios
- Monolithic refactoring

## Prerequisites

1. **Linear Epic with Sub-Issues**
   - Epic created in Linear
   - Sub-issues created with clear titles
   - Each issue tagged with layer (atoms/molecules/organisms)

2. **Implementation Specs**
   - Specs generated for each sub-issue
   - Acceptance criteria defined
   - Dependencies documented
   - Located in `specs/issue-{ID}-*.md`

3. **Clean Repository**
   - Working on main branch
   - No uncommitted changes
   - All tests passing

4. **Tools Available**
   - `tp` CLI configured
   - `gh` CLI authenticated
   - Git worktrees supported
   - Sufficient disk space (6+ worktrees)

## Workflow Phases

### Phase 1: Parallel Implementation (~10-15 minutes)

**Goal**: Implement all sub-issues simultaneously in isolated worktrees.

#### Step 1.1: Fetch Epic and Children

```bash
# Using the slash command (automated)
/implement-epic-parallel-worktrees {EPIC-ID}

# OR manually with tp CLI
tp show {EPIC-ID}
# Note down child issue IDs
```

**Validation**:
- Epic exists in Linear
- All children visible
- Specs exist for each child
- Children in "Ready" status (or have specs)

**Decision Point**: If specs don't exist, run `/plan:3-generate-spec {ISSUE-ID}` for each first.

#### Step 1.2: Create Worktrees for Each Issue

```bash
# For each sub-issue:
git worktree add trees/feature/{ISSUE-ID}-{slug} -b feature/{ISSUE-ID}-{slug}
```

**Example**:
```bash
git worktree add trees/feature/BE-129-field-visibility-abstraction \
  -b feature/BE-129-field-visibility-abstraction
```

**Validation**:
```bash
git worktree list
# Should show all worktrees
```

**Expected Output**:
```
/path/to/repo                                    abc123 [main]
/path/to/repo/trees/feature/BE-129-...          abc123 [feature/BE-129-...]
/path/to/repo/trees/feature/BE-130-...          abc123 [feature/BE-130-...]
```

#### Step 1.3: Launch Parallel Implementation Agents

**Critical**: Launch ALL agents in a SINGLE message for true parallelism.

```bash
# Use pattern-stack-developer agent for Pattern Stack projects
# Use general-purpose for other projects
```

**Agent Prompt Template**:
```markdown
You are implementing issue {ISSUE-ID} in an isolated git worktree.

## Context
- Issue: {ISSUE-ID} - {title}
- Worktree: {worktree_path}
- Spec: {spec_path}
- Base branch: main

## Your Task
1. Change directory to the worktree
2. Read the implementation spec
3. Implement following TDD approach:
   - Write tests first
   - Implement to pass tests
   - Refactor as needed
4. Run quality gates:
   - make format
   - make lint
   - make typecheck
   - make test (or make test-fast)
5. Commit changes with descriptive message
6. Create pull request using gh pr create
7. Report back with:
   - PR number and URL
   - Test results (X/X passed)
   - Quality gate status
   - Any issues encountered

## Expected Return Format
{ISSUE-ID} Implementation Complete

PR: #{number} - {url}
Tests: {passed}/{total} passed
Quality Gates: ✅/❌ for each gate
Status: ✅ Ready for review / ❌ Needs attention
Issues: {none or list}
```

**Validation**:
- All agents launched in single message
- Each agent receives unique worktree path
- Agents don't interfere with each other

**Wait Time**: 10-15 minutes for 6 issues

#### Step 1.4: Collect Implementation Results

**Success Criteria for Each Issue**:
- ✅ PR created
- ✅ All tests passing
- ✅ Quality gates passing (format, lint, typecheck)
- ✅ Commit message follows conventions
- ✅ No critical issues reported

**Decision Point**: If ANY issue fails:
- Minor issues: Note for manual fix, continue
- Critical issues: Pause, investigate in that worktree, fix before proceeding

**Output**: 6 PRs created (#198-#203 in BE-128 case)

---

### Phase 2: Parallel Review (~5-10 minutes)

**Goal**: Review each implementation against its spec with independent agents.

#### Step 2.1: Launch Parallel Review Agents

**Critical**: Launch ALL review agents in a SINGLE message.

**Agent Prompt Template**:
```markdown
Review the implementation of {ISSUE-ID} against its specification and post results to Linear.

## Context
- Issue: {ISSUE-ID} - {title}
- Worktree: {worktree_path}
- Spec: {spec_path}
- PR: #{pr_number}

## Your Task
1. Change to the worktree
2. Read the specification
3. Review implementation against spec:
   - Read implementation files
   - Read test files
   - Verify acceptance criteria met
   - Check for deviations
   - Validate code quality
4. Create comprehensive review with:
   - ✅ Acceptance criteria met
   - ⚠️ Minor issues/suggestions
   - ❌ Critical issues
   - Overall: APPROVED / CHANGES REQUESTED / APPROVED WITH SUGGESTIONS
5. Post review to Linear:
   LOG_LEVEL=info tp comment {ISSUE-ID} "<review>"

## Expected Return
{ISSUE-ID} Review Complete

Posted to Linear: ✅
Acceptance Criteria: X/Y met
Critical Issues: N
Overall: [status]
Key Findings: [list]
```

**Validation**:
- All 6 review agents launched simultaneously
- Each agent reviews correct issue/worktree
- Each agent posts to correct Linear issue

**Wait Time**: 5-10 minutes for 6 reviews

#### Step 2.2: Collect Review Results

**Success Criteria**:
- ✅ All reviews posted to Linear
- ✅ 0 critical issues (or addressed)
- ✅ All acceptance criteria met
- ✅ All implementations APPROVED or APPROVED WITH SUGGESTIONS

**Decision Point**: If critical issues found:
- Fix in worktree
- Re-run quality gates
- Update PR
- Continue

**Output**: 6 detailed reviews posted to Linear

---

### Phase 3: Consolidation (~5-10 minutes)

**Goal**: Merge all sub-branches into single epic branch with clean history.

#### Step 3.1: Create Epic Feature Branch

```bash
# Return to main repository
cd /path/to/repo

# Create epic branch from main
git checkout -b feature/{EPIC-ID}-{slug} main
```

**Example**:
```bash
git checkout -b feature/BE-128-api-facade-pattern main
```

**Validation**:
```bash
git status
# Should show clean working tree on new branch
```

#### Step 3.2: Merge Sub-Branches in Dependency Order

**Critical**: Merge in dependency order, not issue number order!

**Determine Merge Order**:
1. Foundation issues (no dependencies)
2. Issues depending on foundation
3. Issues depending on previous layer
4. Integration/example issues
5. Test suite (validates everything)

**Example for BE-128**:
```bash
# 1. Foundation (atoms layer)
git merge --no-ff feature/BE-129-field-visibility-abstraction \
  -m "merge: integrate field visibility abstraction (BE-129)"

# 2. Independent enhancement (atoms layer)
git merge --no-ff feature/BE-130-enhance-pagination-utilities \
  -m "merge: integrate enhanced pagination utilities (BE-130)"

# 3. Depends on BE-129 (molecules layer)
git merge --no-ff feature/BE-131-create-base-api-facade \
  -m "merge: integrate base API facade classes (BE-131)"

# 4. Depends on BE-131 (organisms layer)
git merge --no-ff feature/BE-132-fastapi-dependency-helpers \
  -m "merge: integrate FastAPI dependency helpers (BE-132)"

# 5. Depends on BE-131, BE-132 (examples)
git merge --no-ff feature/BE-133-update-finance-tracker \
  -m "merge: integrate finance tracker example (BE-133)"

# 6. Validates everything (tests)
git merge --no-ff feature/BE-134-comprehensive-test-suite \
  -m "merge: integrate comprehensive test suite (BE-134)"
```

#### Step 3.3: Resolve Merge Conflicts

**Expected Conflicts**:
- Sub-issues that created stub implementations
- Test placeholders replaced by real tests
- Package __init__.py files

**Resolution Strategy**:
```bash
# For conflicts where real implementation exists:
git checkout --ours {conflicted_file}

# Stage resolved files:
git add {conflicted_file}

# Continue merge:
git commit
```

**Example from BE-128**:
```bash
# BE-133 had stubs for molecules/organisms that were now real
git checkout --ours pattern_stack/molecules/apis/__init__.py
git checkout --ours pattern_stack/molecules/apis/base.py
git checkout --ours pattern_stack/organisms/api/dependencies/__init__.py
git checkout --ours pattern_stack/organisms/api/dependencies/apis.py
git add pattern_stack/molecules/apis/__init__.py
git add pattern_stack/molecules/apis/base.py
git add pattern_stack/organisms/api/dependencies/__init__.py
git add pattern_stack/organisms/api/dependencies/apis.py
git commit -m "merge: integrate finance tracker example (BE-133)

Resolved conflicts by keeping real framework implementations from BE-131 and BE-132.
BE-133's stub implementations were replaced with the production-ready code."
```

**Validation**:
```bash
git status
# Should show clean working tree after each merge
```

**Decision Point**: If unexpected conflicts:
- Pause and manually review
- Understand why conflict occurred
- Resolve carefully
- May indicate issue with original implementation

#### Step 3.4: Run Quality Gates on Combined Branch

```bash
# Format
make format

# Lint
make lint

# Type check
make typecheck

# Tests (may skip integration tests if no DB)
make test-fast
# OR test specific new modules
pytest pattern_stack/__tests__/{atoms,molecules,organisms}/ -v --no-cov
```

**Success Criteria**:
- ✅ Format: All files properly formatted
- ✅ Lint: No linting errors
- ✅ Typecheck: mypy strict passing
- ✅ Tests: All new module tests passing

**Decision Point**: If quality gates fail:
- Investigate which merge caused issue
- Fix in epic branch
- Re-run gates
- Continue

#### Step 3.5: Push Epic Branch and Create PR

```bash
# Push epic branch
git push -u origin feature/{EPIC-ID}-{slug}

# Create epic PR
gh pr create \
  --title "feat: {Epic Title} ({EPIC-ID})" \
  --body "$(cat <<'EOF'
## Epic: {Epic Title}

Implements {high-level description}

**Linear Epic**: {EPIC-ID}
**Sub-Issues**: {list issue IDs}

---

## Summary

{describe what epic accomplishes}

### {Layer} Layer ✅
- **{Sub-Issue}** ({ISSUE-ID}): {description}

### {Layer} Layer ✅
- **{Sub-Issue}** ({ISSUE-ID}): {description}

---

## Architecture

{describe architectural impact}

---

## Implementation Details

### Files Created (X files, ~Y lines)
{list key files}

### Quality Gates ✅
- Format: ✅ Passing
- Lint: ✅ Passing
- Typecheck: ✅ Passing
- Tests: ✅ X passing

---

## Merged Sub-Issues

This PR consolidates the following reviewed and approved PRs:
- ✅ #{PR_NUM} - {ISSUE-ID}: {title}
{repeat for each}

All sub-issues were:
- Implemented in parallel using isolated git worktrees
- Reviewed against specifications by independent agents
- Approved with 0 critical issues
- Posted to Linear with detailed reviews

---

## Breaking Changes

{NONE or list}

---

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"
```

**Output**: Epic PR created (e.g., #204)

#### Step 3.6: Post Epic Summary to Linear

```bash
LOG_LEVEL=info tp comment {EPIC-ID} "🎉 **Epic Implementation Complete!**

**Consolidated PR**: #{epic_pr_number}
**URL**: {epic_pr_url}

## Summary
All {N} sub-issues implemented in parallel, reviewed, and merged into single epic branch.

## Implementation Results
- Total Tests: X passing
- Test Coverage: Y% on new code
- Quality Gates: All passing
- Files Changed: N files, ~X lines
- Breaking Changes: None

## Workflow Highlights
- Parallel worktree implementation
- Independent agent reviews
- All acceptance criteria met

Ready for final review and merge! 🚀"
```

---

### Phase 4: Epic Review (~10-15 minutes)

**Goal**: Comprehensive review of consolidated epic PR.

#### Step 4.1: Launch Epic Review Agent

```bash
# Single comprehensive review agent
```

**Agent Prompt** (see detailed prompt in source):
- Review architecture across all layers
- Verify integration quality
- Assess code quality on combined code
- Check feature completeness
- Validate production readiness
- Post to GitHub PR
- Post summary to Linear

**Wait Time**: 10-15 minutes

#### Step 4.2: Review Epic PR Review

**Success Criteria**:
- ✅ Architecture compliance verified
- ✅ Integration quality assessed
- ✅ No critical issues
- ✅ Production ready
- ✅ Recommendation: APPROVED

**Decision Point**: If issues found:
- Address in epic branch
- Re-run quality gates
- Update PR
- Re-review if needed

---

### Phase 5: Merge & Cleanup (~5 minutes)

#### Step 5.1: Merge Epic PR

**Option A**: Merge via GitHub UI
```bash
# Navigate to PR in browser
# Click "Merge pull request"
# Use "Create a merge commit" (preserves history)
```

**Option B**: Merge via CLI
```bash
gh pr merge {epic_pr_number} --merge --delete-branch
```

**Expected Behavior**:
GitHub will automatically mark individual PRs as merged with the same merge commit!

**Validation**:
```bash
# Check all PRs merged
gh pr list --state merged --limit 10

# Verify main branch
git fetch origin main
git log origin/main --oneline --graph -20
```

#### Step 5.2: Update Linear Issues

```bash
# Update epic to Done
LOG_LEVEL=info tp update {EPIC-ID} --status "Done"

# Update all sub-issues to Done
for issue in {ISSUE-1} {ISSUE-2} ... {ISSUE-N}; do
  LOG_LEVEL=info tp update $issue --status "Done"
done
```

#### Step 5.3: Clean Up Worktrees

```bash
# List worktrees
git worktree list

# Remove each worktree
git worktree remove trees/feature/{ISSUE-1}-{slug}
git worktree remove trees/feature/{ISSUE-2}-{slug}
# ... repeat for each

# OR clean up all at once (if trees directory only contains worktrees)
rm -rf trees/
git worktree prune
```

**Validation**:
```bash
git worktree list
# Should only show main repository
```

#### Step 5.4: Return to Main Branch

```bash
cd /path/to/repo
git checkout main
git pull origin main
```

**Validation**:
```bash
# Verify all changes in main
git log --oneline -10

# Run tests on main
make test-fast
```

---

## Decision Points & Human Oversight

### When to Intervene

1. **Before Phase 1**:
   - Review epic scope (too large? too small?)
   - Verify specs exist and are complete
   - Check architectural impact

2. **During Phase 1** (after implementations):
   - Review PR titles and descriptions
   - Check if any implementation failed
   - Verify PRs were created successfully

3. **During Phase 2** (after reviews):
   - Read review summaries
   - Address any critical issues
   - Decide if ready for consolidation

4. **During Phase 3** (after merges):
   - Review merge conflict resolutions
   - Check quality gate results
   - Review epic PR description

5. **During Phase 4** (after epic review):
   - Read comprehensive review
   - Decide if ready to merge
   - Final approval

6. **Before Phase 5**:
   - Final check of epic PR
   - Confirm merge strategy
   - Approve merge

### What to Inspect Manually

**Always Inspect**:
- Merge conflict resolutions
- Epic PR description accuracy
- Final quality gate results
- Review findings (especially warnings)

**Sometimes Inspect**:
- Individual PR descriptions (if time permits)
- Test coverage reports
- Specific implementation details for novel patterns

**Rarely Inspect** (trust automation):
- Individual test implementations (if gates pass)
- Formatting/linting details
- Individual commit messages

---

## Success Metrics

### BE-128 Results (Baseline)

- **Scope**: 6 issues, 3,046 lines added
- **Time**: ~35 minutes total (vs 40-50 hours sequential)
- **Speed**: 80-90x improvement
- **Quality**: 100% acceptance criteria met
- **Issues**: 0 critical, 3 minor suggestions
- **PRs**: 7 created (6 individual + 1 epic), all merged
- **Tests**: 96 passing, 100% coverage on new code
- **Efficiency**: ~1,721 lines/hour (vs ~60 lines/hour typical)

### Target Metrics for Future Epics

- ✅ 0 critical issues in reviews
- ✅ 100% acceptance criteria met
- ✅ All quality gates passing
- ✅ <1 hour total time for 4-6 issues
- ✅ <30 minutes per issue (parallel time)
- ✅ Clean merge history
- ✅ 100% test coverage on new code

---

## Common Pitfalls & Solutions

### Pitfall 1: Issues Not Independent

**Symptom**: Agents blocked waiting for other implementations

**Solution**:
- Ensure proper dependency analysis before starting
- Create stubs for dependencies if needed
- Implement foundation issues first, then parallelize

### Pitfall 2: Merge Conflicts Too Complex

**Symptom**: Can't automatically resolve conflicts

**Solution**:
- Review conflict carefully
- May indicate architectural problem
- Consider reimplementing conflicting issue
- Or merge sequentially instead of parallel

### Pitfall 3: Quality Gates Fail on Combined Branch

**Symptom**: Tests pass individually but fail when merged

**Solution**:
- Usually indicates missing integration tests
- May need to implement integration tests first
- Or indicates circular dependency (architectural problem)

### Pitfall 4: Specs Missing or Incomplete

**Symptom**: Agents produce incorrect implementations

**Solution**:
- Generate specs first: `/plan:3-generate-spec {ISSUE-ID}`
- Review specs before starting implementation
- Ensure acceptance criteria are clear

### Pitfall 5: Worktree Disk Space

**Symptom**: Can't create all worktrees

**Solution**:
- Clean up old worktrees first
- Increase available disk space
- Reduce parallelism (implement in batches)

---

## Variations & Adaptations

### Smaller Epics (2-3 Issues)

- Still use worktrees (no downside)
- Still parallelize (even 2x speedup valuable)
- May skip epic consolidation (merge individually)
- Lighter weight review process

### Larger Epics (8+ Issues)

- Batch into groups of 6
- Do multiple rounds of parallel implementation
- More careful dependency analysis
- May need intermediate integration testing

### Non-Pattern-Stack Projects

- Use `general-purpose` agent instead of `pattern-stack-developer`
- Adapt quality gates to project conventions
- Adjust test commands
- May need different conflict resolution strategies

### Without Linear Integration

- Skip `tp comment` commands
- Use GitHub comments instead
- Post reviews to PRs directly
- Still use parallel workflow

### Solo Development (No AI)

- Still use worktrees (excellent for focus)
- Implement sequentially in isolated environments
- Merge using same consolidation strategy
- Manual reviews instead of agent reviews

---

## Troubleshooting

### Issue: Agent Gets Stuck

**Diagnosis**: Check agent timeout, check if waiting for input

**Solution**:
- Kill agent if needed
- Manually complete in worktree
- Continue with other agents

### Issue: PR Creation Fails

**Diagnosis**: Check gh CLI authentication, check network

**Solution**:
- Re-authenticate: `gh auth login`
- Create PR manually
- Update agent prompt with PR number

### Issue: Tests Fail in Worktree

**Diagnosis**: Check if shared state, check dependencies

**Solution**:
- May need to run `uv sync` in each worktree
- Check if tests require database
- May need to skip integration tests

### Issue: Merge Creates Broken Code

**Diagnosis**: Check quality gates on epic branch

**Solution**:
- Fix directly in epic branch
- Re-run quality gates
- Update epic PR
- Don't go back to worktrees

---

## Best Practices

1. **Keep Issues Small**: 1-6 hours of work ideal
2. **Clear Specs First**: Don't parallelize without specs
3. **Trust But Verify**: Review summaries, not every detail
4. **Clean Merge History**: Use `--no-ff` for clarity
5. **Descriptive Commits**: Clear merge messages
6. **Dependency Order**: Merge foundation first
7. **Quality Gates**: Run on combined code
8. **Document Deviations**: Note any spec changes
9. **Celebrate Success**: Recognize the efficiency gains
10. **Learn & Adapt**: Refine process each iteration

---

## Conclusion

This workflow delivered 80-90x speed improvement for BE-128 epic. Success depends on:
- Well-defined, independent issues
- Clear specifications with acceptance criteria
- Trust in automation with strategic human oversight
- Clean architectural boundaries

**When it works well**: It's magical - parallel development at scale.

**When it doesn't**: Fall back to sequential implementation, investigate root causes.

**The key**: Knowing when to use this workflow vs. traditional approaches.

---

**Document Version**: 1.0.0
**Last Updated**: 2025-11-11
**Validated On**: BE-128 (Enhanced API Facade Pattern)
**Status**: Production-Ready
