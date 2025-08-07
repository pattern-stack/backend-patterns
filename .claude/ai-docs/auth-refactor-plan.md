# Auth Feature Refactor Plan

## Current State
- ✅ Models, Schemas, Service implemented
- ❌ Repository pattern is overkill for current needs
- ❌ No event emission yet

## Proposed Simplification

### 1. Remove Repository Pattern
Move the actually needed queries back into AuthService:
- `check_lockout_status()` - Keep in service, it's business logic
- `track_login_attempt()` - Already in service
- Token validation queries - Simple enough for service

Delete these (not needed for auth to function):
- `get_recent_login_attempts()` - Reporting concern
- `cleanup_expired_tokens()` - Maintenance task
- `count_failed_attempts()` - Inline into lockout check

### 2. Keep Service Lean and Focused

```python
class AuthService:
    # Core auth operations only
    async def create_tokens(...)     # Create access/refresh pair
    async def validate_token(...)    # Check token validity
    async def refresh_tokens(...)    # Refresh token flow
    async def revoke_token(...)      # Single token revocation
    
    # Session management
    async def create_session(...)    # New session
    async def validate_session(...)  # Check session
    async def terminate_session(...) # End session
    
    # Login security
    async def track_login_attempt(...)  # Record attempt
    async def is_account_locked(...)    # Check lockout (simplified)
```

### 3. Remove Analytics Queries (for now)
These would move to a future analytics component:
- Login attempts by time window
- Token usage statistics  
- Session metrics
- Failed login patterns

## Files to Update
1. Delete `repository.py`
2. Simplify `service.py` 
3. Update `__init__.py` exports

## Future State
When analytics component is ready:
- Service emits events on every state change
- Events are structured as facts
- Analytics queries live in separate analytics layer
- No transformation needed in warehouse

## Decision Point
Do we want to:
1. Keep the current implementation as-is (works fine, just verbose)
2. Do the refactor now (cleaner, aligns with vision)
3. Wait and refactor when we build the analytics layer

The code works either way - this is about architectural purity.