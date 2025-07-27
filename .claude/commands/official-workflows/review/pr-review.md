# Pull Request Review Workflow

Use this command to conduct thorough, consistent PR reviews.

## Quick Start
```
/review-pr PodcastPartner/Backend#123
```

## PR Review Checklist

### 1. Administrative Review
- [ ] PR linked to Linear ticket
- [ ] Title follows format: `type(scope): description`
- [ ] Description explains what and why
- [ ] Target branch is correct
- [ ] No merge conflicts

### 2. Architecture Review
- [ ] Follows atomic architecture patterns
- [ ] Import rules respected
- [ ] Layer responsibilities maintained
- [ ] No circular dependencies
- [ ] Domain objects, not services

### 3. Code Quality Review
- [ ] Consistent code style
- [ ] Meaningful variable/function names
- [ ] Appropriate abstraction levels
- [ ] DRY principles followed
- [ ] SOLID principles applied

### 4. Test Review
- [ ] Tests exist for new code
- [ ] Tests are meaningful (not just coverage)
- [ ] Edge cases covered
- [ ] Mocks used appropriately
- [ ] Tests follow AAA pattern

### 5. Documentation Review
- [ ] Docstrings for public methods
- [ ] Complex logic explained
- [ ] API changes documented
- [ ] README updated if needed
- [ ] Type hints complete

## Interactive Review Process

When you run `/review-pr`, I will:

### 1. Fetch PR Information
```
Fetching PR #123 from PodcastPartner/Backend...

Title: feat(podcast): implement upload endpoint
Author: @doug
Linear: BACK-31
Changes: +347 -12 (8 files)
```

### 2. Automated Checks
```
Running automated checks...
✅ Lint: Passed
✅ Type Check: Passed
✅ Tests: 142 passed
✅ Coverage: 87.3% (+2.1%)
⚠️  Architecture: 1 warning
```

### 3. Architecture Analysis
```
Architecture Compliance Check:
⚠️ Warning in app/features/podcast/podcast.py:45
   Importing from molecules layer (PodcastAPI)
   
   Features should not import from molecules.
   Suggested fix: Move logic to domain object
```

### 4. Code Review Comments

#### Comment Types

**🔧 Required Change**
```python
# In app/features/podcast/podcast.py
async def create(self, data):  # 🔧 Missing type hints
    # Should be:
    async def create(self, db: AsyncSession, data: PodcastCreate) -> PodcastModel:
```

**💡 Suggestion**
```python
# In app/features/podcast/schemas/output.py
class PodcastResponse(BaseModel):
    id: UUID
    title: str
    # 💡 Consider adding computed property for duration_formatted
```

**❓ Question**
```python
# In app/molecules/apis/podcast_api.py
if not user.is_active:
    raise PermissionError()  # ❓ Should this be 403 or 401?
```

**✅ Praise**
```python
# In app/__tests__/features/podcast/test_podcast.py
# ✅ Excellent test coverage and edge case handling!
```

### 5. Review Summary
```
PR Review Summary for #123
─────────────────────────
Required Changes: 3
Suggestions: 5
Questions: 2

Overall: Needs minor changes

Key Issues:
1. Missing type hints in 3 methods
2. Import violation in features layer
3. Incomplete error handling

Strengths:
- Good test coverage
- Clear separation of concerns
- Follows naming conventions
```

## Review Comment Templates

### Architecture Violation
```markdown
🔧 **Architecture Violation**: Features importing from molecules

This import violates our unidirectional dependency rule:
```python
from app.molecules.apis.podcast_api import PodcastAPI
```

**Fix**: Move the logic into the domain object or pass the needed data as parameters.

See: [Architecture Guidelines](link-to-docs)
```

### Missing Tests
```markdown
🔧 **Missing Test Coverage**: No tests for error cases

The `create` method should test:
- Invalid input data
- Database constraint violations
- Storage failures

Example test:
```python
async def test_create_with_invalid_data(self):
    with pytest.raises(ValidationError):
        await podcast.create(db, invalid_data)
```
```

### Performance Concern
```markdown
💡 **Performance**: Consider pagination for large results

The `list_all` method could return thousands of records. Consider:
1. Adding pagination parameters
2. Implementing cursor-based pagination
3. Adding a default limit

Reference: `app/atoms/api/pagination.py`
```

## Review Patterns

### Pattern 1: New Feature Review
Focus areas:
1. Architecture compliance
2. Test coverage
3. Documentation
4. Error handling
5. Performance implications

### Pattern 2: Bug Fix Review
Focus areas:
1. Root cause addressed
2. Regression test added
3. No side effects
4. Related bugs considered
5. Changelog updated

### Pattern 3: Refactoring Review
Focus areas:
1. Behavior unchanged
2. Tests still pass
3. Performance maintained
4. Complexity reduced
5. Documentation updated

## Code Quality Metrics

### Complexity Analysis
```
Cyclomatic Complexity:
- podcast.py: avg 3.2 (✅ Good)
- upload_workflow.py: avg 8.7 (⚠️ High)
  - consider breaking down `process_upload`
```

### Duplication Check
```
Code Duplication:
⚠️ Similar code blocks detected:
- app/features/podcast/podcast.py:45-67
- app/features/video/video.py:23-45
Consider extracting to shared utility
```

## Review Decision Tree

```
1. Are there blocking issues?
   ├─ Yes → Request Changes
   │   └─ List required fixes
   └─ No → Continue
   
2. Are there non-blocking suggestions?
   ├─ Yes → Approve with Comments
   │   └─ Mark as suggestions
   └─ No → Continue

3. Is code exemplary?
   ├─ Yes → Approve with Praise
   └─ No → Approve
```

## Review Comments Best Practices

### DO:
- ✅ Be specific with line numbers
- ✅ Provide examples for fixes
- ✅ Explain the "why"
- ✅ Acknowledge good patterns
- ✅ Link to documentation

### DON'T:
- ❌ Nitpick style if automated
- ❌ Request out-of-scope changes
- ❌ Block on preferences
- ❌ Forget positive feedback
- ❌ Review tired or rushed

## Automated Review Tools

### Pre-Review Checks
```bash
# Run locally before review
./scripts/pre-review.sh

Checking:
- [ ] Lint compliance
- [ ] Type checking
- [ ] Test coverage
- [ ] Architecture rules
- [ ] Security scan
```

### Review Helpers
```
/review-pr --focus architecture
# Deep dive on architecture compliance

/review-pr --focus tests
# Focus on test quality and coverage

/review-pr --quick
# Quick sanity check for small PRs
```

## Post-Review Actions

### For Approvals
1. ✅ Approve in GitHub
2. 📝 Update Linear ticket
3. 🚀 Trigger deployment (if applicable)

### For Changes Requested
1. 📝 Clear action items
2. 🔗 Link to examples
3. ⏰ Set expectations
4. 🤝 Offer to pair

### For Questions
1. 💬 Start discussion thread
2. 📞 Schedule sync if complex
3. 📚 Document decisions

## Review Metrics

Track review quality:
- Average review time: < 24 hours
- Defect escape rate: < 5%
- Review iterations: < 3
- Post-merge issues: < 1%

## Ready to Review?

Type `/review-pr <PR-URL>` to start an interactive PR review!