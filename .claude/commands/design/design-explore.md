# Design Exploration Workflow

## Purpose
Systematically explore architectural designs, create multiple drafts, consolidate findings, and incorporate feedback.

## Workflow Phases

### Phase 1: Exploration
Create multiple design documents exploring different approaches to a problem.

**Instructions:**
1. Create design docs in `.claude/ai-docs/` with descriptive names
2. Explore different approaches (don't commit to one immediately)
3. Create variations (v1, v2, etc.) as understanding evolves
4. Add inline notes/questions using HTML comments or markdown quotes

**Example:**
```markdown
# Pattern Stack Framework Architecture V2

## Design Approach
[content]

> **Note**: Should we use inheritance or composition here?
> **Question**: How does this scale to 1000+ entities?
```

### Phase 2: Consolidation
Once design stabilizes, organize and refine documents.

**Instructions:**
1. Create proper folder structure in `docs/`
2. Move documents from `.claude/ai-docs/` to final location
3. Archive outdated versions (rename with `-archived` suffix)
4. Create synthesis documents (like multi-pattern-examples.md)
5. Update cross-references between documents

### Phase 3: Review & Notes
User adds feedback, AI addresses systematically.

**Instructions for User:**
1. Add notes inline in documents using:
   - `> **Note**: [your thought]`
   - `<!-- TODO: [question] -->`
   - `**Question**: [inquiry]`

**Instructions for AI:**
1. Review all notes systematically
2. Create a discussion document addressing each point
3. Propose solutions with pros/cons
4. Wait for user decision before modifying original docs

### Phase 4: Finalization
Incorporate decisions and commit.

**Instructions:**
1. Update documents based on decisions
2. Remove addressed notes/questions
3. Create clean commit history:
   - First commit: Core design
   - Second commit: Refinements
   - Third commit: Implementation notes

## Command Template

```markdown
I want to explore [DESIGN TOPIC]. Let's use the design exploration workflow:

1. Create draft architecture documents for different approaches
2. Include questions and tradeoffs
3. We'll review and consolidate later
```

## Example Usage

**User**: "I want to explore how Pattern Stack should handle multi-tenancy. Let's use the design exploration workflow."

**AI Creates**:
- `.claude/ai-docs/multi-tenancy-approach-1-schema-separation.md`
- `.claude/ai-docs/multi-tenancy-approach-2-row-level-security.md`
- `.claude/ai-docs/multi-tenancy-approach-3-hybrid.md`

**User**: "I like approach 2. Let's consolidate and add my notes about performance concerns."

**AI**:
- Moves to `docs/patterns/multi-tenancy-design.md`
- Archives other approaches
- Addresses performance notes systematically

## Benefits

1. **No Premature Commitment**: Explore multiple approaches before deciding
2. **Clean History**: Drafts in `.claude/ai-docs/` don't clutter main docs
3. **Systematic Review**: Notes addressed comprehensively, not ad-hoc
4. **Knowledge Preservation**: Archived versions maintain decision history
5. **Collaborative**: Clear phases for human creativity and AI assistance
