# Design Review Workflow

## Purpose
Systematically review design documents with inline notes and structured feedback resolution.

## Note Formats

### For Users
Add notes directly in the document using these formats:

```markdown
> **Note**: This seems complex - should we simplify?

> **Question**: How does this handle edge case X?

> **TODO**: Need to add example for this pattern

> **Concern**: Performance implications of this approach?

<!-- REVIEW: Alternative approach might be better here -->
```

### For AI
When reviewing notes, create a structured response:

## Review Response Template

```markdown
## Design Review: [Document Name]

### Notes Summary
[X total notes found across Y documents]

### Note 1: [Location]
**Your note**: "[quote the note]"

**Analysis**:
[Explain the consideration]

**Options**:
1. **Option A**: [Description]
   - Pros: [list]
   - Cons: [list]

2. **Option B**: [Description]
   - Pros: [list]
   - Cons: [list]

**Recommendation**: [Your recommendation with reasoning]

### Note 2: [Location]
[Continue for each note...]

### Consolidated Recommendations
1. [Action item 1]
2. [Action item 2]
3. [Decision needed from user]

### Questions for User
- [Specific question requiring user input]
- [Another question]
```

## Workflow

### Step 1: User Adds Notes
User reviews documents and adds inline notes using the formats above.

### Step 2: Request Review
User says: "Review my notes in the design docs"

### Step 3: AI Systematic Review
AI:
1. Scans all documents for notes
2. Creates structured review document
3. Addresses each note with analysis
4. Proposes solutions
5. Asks clarifying questions

### Step 4: Decision & Implementation
User reviews AI's response and makes decisions:
- "Let's go with Option A for note 1, Option B for note 2"
- "Update the docs based on these decisions"

### Step 5: Clean Implementation
AI updates documents:
- Implements decided changes
- Removes resolved notes
- Adds implementation details
- Commits with clear message

## Example

**User adds to doc**:
```markdown
## State Machine Design

States will be generic: INITIAL → ACTIVE → COMPLETED

> **Note**: Should this be more generic? state_1, state_2, state_3?
```

**AI Review**:
```markdown
### Note 1: State Machine Design (line 43)
**Your note**: "Should this be more generic? state_1, state_2, state_3?"

**Analysis**:
The state names balance semantic meaning with flexibility.

**Options**:
1. **Semantic names** (current): INITIAL → ACTIVE → COMPLETED
   - Pros: Self-documenting, intuitive mapping
   - Cons: May not fit all domains perfectly

2. **Generic numbers**: STATE_1 → STATE_2 → STATE_3
   - Pros: Completely domain-agnostic
   - Cons: Loses semantic meaning, harder to understand

3. **Abstract lifecycle**: CREATED → PROCESSING → FINALIZED
   - Pros: More abstract than current, still meaningful
   - Cons: Still somewhat prescriptive

**Recommendation**: Keep semantic names but make them more abstract (Option 3)
```

## Benefits

1. **Non-Disruptive**: Notes don't break document flow
2. **Comprehensive**: Every note gets addressed
3. **Traceable**: Clear decision history
4. **Collaborative**: Structured human-AI interaction
5. **Clean Output**: Notes removed after resolution
