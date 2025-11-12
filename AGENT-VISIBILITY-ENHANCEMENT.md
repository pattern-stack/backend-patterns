# AGENT Visibility Enhancement

## Overview

Enhancement to the Enhanced API Facade Pattern (BE-128 epic) to add **AGENT visibility level** for AI-focused applications.

## Key Changes

### 1. Fifth Visibility Level: AGENT

Add AGENT visibility between PUBLIC and OWNER for AI agent context:

**Visibility Hierarchy**:
```
PUBLIC (lowest) → AGENT → OWNER → ADMIN → INTERNAL (never exposed)
```

**Purpose**: Allow AI agents to access business context needed for suggestions while excluding owner's private data.

### 2. Updated Components

#### BE-129: Field Visibility Abstraction
- **Change**: Add AGENT to FieldVisibility enum (5 levels instead of 4)
- **New Helper**: `agent_field()` function
- **Use Cases**:
  - Deal context (value, stage, close_date)
  - Contact info (for AI email generation)
  - Conversation history (for AI suggestions)
  - Activity timeline (for next action suggestions)
- **Excludes**: Private notes, personal reminders, owner strategy

#### BE-131: Base API Facade Classes
- **Change**: Add TAgent as third generic parameter
- **New Signature**: `SchemaBasedAPIBase[TModel, TPublic, TAgent, TOwner, TAdmin]`
- **New Attribute**: `agent_schema: Type[TAgent]`
- **New Method**: `_is_agent(viewer: Any) -> bool` (default implementation checks `is_agent` attribute)
- **Updated Logic**: `get_response_schema()` checks admin → owner → **agent** → public

#### BE-132: FastAPI Dependency Helpers
- **Enhancement**: Support AI agent authentication pattern
- **New Dependency**: `get_ai_agent()` for X-Agent-Key header validation
- **New Class**: `AIAgent` principal with `is_agent=True` flag

#### BE-133: Finance Tracker Example
- **Enhancement**: Demonstrate agent usage with Transaction schemas
- **New Schemas**:
  - `TransactionPublic`: id, amount, date, category
  - `TransactionAgent`: extends Public + account_name, notes, stage_history
  - `TransactionOwner`: extends Agent + private_notes, personal_reminders
  - `TransactionAdmin`: extends Owner + audit fields

#### BE-134: Comprehensive Test Suite
- **Enhancement**: Add agent-level tests to all test suites
- **Coverage**: Test agent schema selection, serialization, permissions
- **New Tests**: ~15 additional test cases for agent scenarios

### 3. Implementation Example

```python
# Field visibility with agent support
from pattern_stack.atoms.api import public_field, agent_field, owner_field

class AccountResponse(BaseModel):
    # Everyone sees
    id: UUID = public_field()
    name: str = public_field()

    # AI agents see (for context)
    value: Decimal = agent_field()
    stage: str = agent_field()
    contact_email: str = agent_field()
    activity_summary: dict = agent_field()

    # Only owner sees (private strategy)
    private_notes: str | None = owner_field()
    personal_reminders: list[str] = owner_field()

# Schema hierarchy
class AccountPublic(BaseModel):
    id: UUID
    name: str

class AccountAgent(AccountPublic):  # Extends public
    value: Decimal | None
    stage: str
    contact_email: str | None
    activity_summary: dict

class AccountOwner(AccountAgent):  # Extends agent
    private_notes: str | None
    personal_reminders: list[str]

class AccountAdmin(AccountOwner):  # Extends owner
    created_by_id: UUID
    audit_log: list[dict]

# API facade with agent support
class AccountAPI(
    SchemaBasedAPIBase[
        Account,
        AccountPublic,
        AccountAgent,  # New parameter
        AccountOwner,
        AccountAdmin,
    ]
):
    public_schema = AccountPublic
    agent_schema = AccountAgent  # New attribute
    owner_schema = AccountOwner
    admin_schema = AccountAdmin

    def _is_owner(self, viewer, resource):
        return resource.owner_user_id == viewer.id

    def _is_agent(self, viewer):
        """AI agents identified by is_agent flag."""
        return getattr(viewer, "is_agent", False)
```

### 4. Use Cases

**AI Stage Suggestion Endpoint**:
```python
@router.get("/{account_id}/ai/suggest-next-stage")
async def ai_suggest_next_stage(
    account_id: UUID,
    ai_agent: Annotated[AIAgent, Depends(get_ai_agent)],
    account_api: Annotated[AccountAPI, Depends(get_account_api)],
):
    # Agent gets AccountAgent schema (has context, not private notes)
    account_data = await account_api.get_account(db, account_id, ai_agent)

    # AI sees: value, stage, contact_info, activity_summary
    # AI does NOT see: private_notes, personal_reminders
    suggestion = analyze_next_stage(account_data)
    return {"suggestion": suggestion}
```

**AI Email Generation**:
```python
@router.post("/{account_id}/ai/generate-email")
async def ai_generate_email(
    account_id: UUID,
    ai_agent: Annotated[AIAgent, Depends(get_ai_agent)],
):
    account_data = await account_api.get_account(db, account_id, ai_agent)

    # AI sees contact info for personalization
    # AI sees deal context for relevance
    # AI does NOT see owner's private strategy notes
    email = generate_email_draft(account_data)
    return {"draft": email}
```

### 5. Benefits

1. **Clear AI Boundaries** 🤖
   - AI sees what it needs for suggestions
   - AI doesn't see owner's private thoughts
   - Explicit permission model

2. **Privacy Protection** 🔒
   - Owners can keep private notes private
   - AI can't access sensitive strategy
   - Clear audit trail of AI access

3. **Context for AI** 💡
   - Enough data for intelligent suggestions
   - Deal history for pattern recognition
   - Contact info for personalization

4. **Future Extensibility** 🚀
   - Different agent types (email vs. stage vs. analysis)
   - Agent-specific field access
   - Audit logging per agent

### 6. Migration Impact

**Breaking Changes**: None - this is additive only

**Backward Compatibility**:
- Existing 4-parameter usage still works
- Optional upgrade path to 5-parameter with agent support
- Default `_is_agent()` returns False if not overridden

### 7. Testing Strategy

**New Test Coverage**:
- Enum tests: Verify AGENT level exists and positioned correctly
- Helper tests: Test `agent_field()` function
- Schema selection: Test agent schema returned for agents
- Serialization: Test agent sees correct fields
- Permission checks: Test `_is_agent()` logic
- Integration: Full request-response cycle with AI agent

**Target**: 90%+ coverage including agent scenarios

## Implementation Order

1. ✅ **BE-129**: Add AGENT to FieldVisibility enum + agent_field()
2. ✅ **BE-130**: (No changes - pagination helpers are orthogonal)
3. ✅ **BE-131**: Add TAgent parameter + agent_schema + _is_agent()
4. ✅ **BE-132**: Add AIAgent authentication (optional enhancement)
5. ✅ **BE-133**: Demonstrate with Transaction example
6. ✅ **BE-134**: Add comprehensive agent testing

## Status

- **Approved**: Yes - architectural review complete
- **Specs Updated**: In progress
- **Ready for Implementation**: BE-129, BE-131 (foundational)

## Questions & Answers

**Q: Why between PUBLIC and OWNER?**
A: AI needs business context (value, stage, contacts) but shouldn't see owner's personal strategy notes.

**Q: Can agents modify data?**
A: No - agents get read-only access via permission checks. They can suggest but not modify.

**Q: How do we identify AI agents?**
A: Default implementation checks `is_agent` attribute. Can customize via API key scopes, roles, or service accounts.

**Q: What if I don't need agent support?**
A: Optional - keep using 4-parameter signature. Agent support is additive, not required.

---

**Updated**: 2025-11-11
**Epic**: BE-128 Enhanced API Facade Pattern with Permission Filtering
