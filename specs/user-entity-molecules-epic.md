# User Entity - Molecules Layer Epic Specification

## Epic Overview

**Title**: User Entity - Molecules Layer Implementation  
**Objective**: Implement the User entity in the molecules layer that composes auth and users features into a complete domain object with API facade and workflows.  
**Status**: Specification  
**Created**: 2025-01-11  

## Architecture Context

Following Atomic Architecture v2.1, the molecules layer contains:
- **Entities** (`molecules/entities/`) - Domain objects that compose multiple feature services
- **API Facades** (`molecules/apis/`) - Clean interfaces with response shaping and permission checks
- **Workflows** (`molecules/workflows/`) - Multi-entity orchestration for complex operations

## Task Breakdown

### Task 1: Base User Entity Implementation

**Purpose**: Create the core User entity that composes multiple feature services

**Location**: `pattern_stack/molecules/entities/user.py`

**Implementation**:
```python
class UserEntity:
    """Domain entity composing auth, users, and session services."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self._user_service = UserService()
        self._auth_service = AuthService()
        self._session_service = SessionService()
    
    # Core operations
    async def get(self, user_id: UUID) -> Optional[UserModel]
    async def create(self, user_data: UserCreate) -> UserModel
    async def update(self, user_id: UUID, data: UserUpdate) -> UserModel
    async def delete(self, user_id: UUID) -> bool
    
    # Composite operations
    async def create_with_credentials(
        self, 
        user_data: UserCreate,
        auth_data: AuthCreate
    ) -> UserWithAuth
    
    async def get_with_profile(self, user_id: UUID) -> UserComplete
    async def get_active_sessions(self, user_id: UUID) -> List[Session]
```

**Acceptance Criteria**:
- [ ] Composes UserService, AuthService, SessionService
- [ ] Provides single interface for all user operations
- [ ] Handles transactions for multi-service operations
- [ ] Emits domain events for state changes

### Task 2: User Entity Domain Methods

**Purpose**: Implement rich domain methods that orchestrate multiple services

**Methods to Implement**:
- `authenticate(credentials)` - Full auth flow with session creation
- `change_password(user_id, old_password, new_password)` - With validation
- `reset_password(user_id, token, new_password)` - Password reset flow
- `update_profile(user_id, profile_data)` - Coordinated profile updates
- `suspend(user_id, reason)` - Suspend user with session revocation
- `reactivate(user_id)` - Reactivate suspended user
- `assign_role(user_id, role_id)` - Role assignment with permission cascade
- `remove_role(user_id, role_id)` - Role removal
- `export_user_data(user_id)` - GDPR compliance export
- `anonymize(user_id)` - GDPR right to be forgotten
- `get_recent_activity(user_id, limit)` - Activity aggregation

**Acceptance Criteria**:
- [ ] All methods use proper transaction boundaries
- [ ] Methods emit appropriate domain events
- [ ] Error handling with descriptive exceptions
- [ ] Proper cleanup on failure (rollback)

### Task 3: User API Facade

**Purpose**: Provide clean API interface with response shaping

**Location**: `pattern_stack/molecules/apis/user_api.py`

#### Task 3a: Core API Methods

```python
class UserAPI:
    """User API facade - Clean interface to User entity."""
    
    async def get_user(
        db: AsyncSession, 
        user_id: UUID, 
        current_user: User
    ) -> UserResponse
    
    async def list_users(
        db: AsyncSession,
        filters: UserFilters,
        current_user: User,
        pagination: Pagination
    ) -> PaginatedResponse[UserResponse]
    
    async def register_user(
        db: AsyncSession,
        registration_data: UserRegistration
    ) -> UserRegistrationResponse
    
    async def update_user(
        db: AsyncSession,
        user_id: UUID,
        update_data: UserUpdate,
        current_user: User
    ) -> UserResponse
    
    async def delete_user(
        db: AsyncSession,
        user_id: UUID,
        current_user: User
    ) -> DeleteResponse
```

#### Task 3b: Dashboard & Composite APIs

```python
    async def get_user_dashboard(
        db: AsyncSession,
        user_id: UUID,
        current_user: User
    ) -> UserDashboard
    
    async def get_user_profile(
        db: AsyncSession,
        user_id: UUID,
        current_user: User
    ) -> UserProfile
    
    async def get_user_settings(
        db: AsyncSession,
        user_id: UUID,
        current_user: User
    ) -> UserSettings
```

#### Task 3c: Response Shaping

```python
    def _shape_user_response(
        user: UserModel, 
        current_user: User
    ) -> UserResponse:
        """Shape response based on viewer permissions."""
        
    def _filter_sensitive_fields(
        data: dict,
        current_user: User
    ) -> dict:
        """Remove sensitive fields based on permissions."""
```

**Acceptance Criteria**:
- [ ] Clean method signatures for organisms to use
- [ ] Response shaping based on viewer context
- [ ] Permission checks integrated (not separate)
- [ ] Consistent error responses
- [ ] Proper session management

### Task 4: User Registration Workflow

**Purpose**: Complete registration flow with verification

**Location**: `pattern_stack/molecules/workflows/user_registration.py`

**Flow**:
```python
class UserRegistrationWorkflow:
    """Multi-step user registration process."""
    
    async def execute(
        self,
        db: AsyncSession,
        registration_data: RegistrationRequest
    ) -> RegistrationResult:
        """
        Steps:
        1. Validate email uniqueness
        2. Create user entity
        3. Create auth credentials
        4. Generate verification token
        5. Send verification email (async)
        6. Create welcome notification
        7. Emit registration event
        8. Create audit log
        """
```

**Acceptance Criteria**:
- [ ] Transactional integrity (all or nothing)
- [ ] Async task queuing for emails
- [ ] Proper error messages for validation failures
- [ ] Event emission for downstream systems
- [ ] Audit trail creation

### Task 5: User Authentication Workflow

**Purpose**: Complete authentication flow with 2FA support

**Location**: `pattern_stack/molecules/workflows/user_authentication.py`

**Flow**:
```python
class UserAuthenticationWorkflow:
    """Complete authentication process."""
    
    async def authenticate(
        self,
        db: AsyncSession,
        credentials: LoginCredentials,
        device_info: DeviceInfo
    ) -> AuthenticationResult:
        """
        Steps:
        1. Validate credentials
        2. Check account status (active/suspended/locked)
        3. Check 2FA requirement
        4. Handle 2FA if required
        5. Create session
        6. Update last_login
        7. Check for suspicious activity
        8. Emit login event
        9. Create audit log
        """
```

**Acceptance Criteria**:
- [ ] Rate limiting checks
- [ ] Account lockout after failed attempts
- [ ] 2FA support (TOTP/SMS)
- [ ] Device fingerprinting
- [ ] Geo-location validation
- [ ] Session management

### Task 6: User Lifecycle Workflow

**Purpose**: Handle user state transitions

**Location**: `pattern_stack/molecules/workflows/user_lifecycle.py`

**Workflows**:
```python
class UserLifecycleWorkflow:
    """User state management workflows."""
    
    async def activate_user(
        self,
        db: AsyncSession,
        user_id: UUID,
        verification_token: str
    ) -> ActivationResult:
        """Email verification → activation → welcome."""
    
    async def suspend_user(
        self,
        db: AsyncSession,
        user_id: UUID,
        reason: str,
        admin_user: User
    ) -> SuspensionResult:
        """Suspend → revoke sessions → notify."""
    
    async def delete_user(
        self,
        db: AsyncSession,
        user_id: UUID,
        deletion_type: DeletionType
    ) -> DeletionResult:
        """Soft delete → anonymize → archive."""
    
    async def recover_account(
        self,
        db: AsyncSession,
        email: str,
        recovery_token: str
    ) -> RecoveryResult:
        """Verify identity → reset → notify."""
```

**Acceptance Criteria**:
- [ ] State machine validation
- [ ] Cascading updates to related entities
- [ ] Data retention compliance
- [ ] Notification delivery
- [ ] Audit logging

### Task 7: Testing Suite

**Purpose**: Comprehensive test coverage for molecules layer

**Test Structure**:
```
pattern_stack/__tests__/molecules/
├── entities/
│   ├── test_user_entity.py
│   ├── test_user_entity_composite.py
│   └── test_user_entity_transactions.py
├── apis/
│   ├── test_user_api.py
│   ├── test_user_api_permissions.py
│   └── test_user_api_responses.py
└── workflows/
    ├── test_registration_workflow.py
    ├── test_authentication_workflow.py
    └── test_lifecycle_workflow.py
```

**Test Categories**:
- Unit tests for entity methods
- Integration tests for multi-service operations
- Transaction rollback tests
- Permission validation tests
- Response shaping tests
- Workflow orchestration tests
- Event emission tests

**Acceptance Criteria**:
- [ ] 90% code coverage for molecules layer
- [ ] All happy paths tested
- [ ] Edge cases and error conditions tested
- [ ] Mock service dependencies
- [ ] Test transaction boundaries
- [ ] Test event emissions

## Technical Decisions

### Service Injection Pattern
```python
class UserEntity:
    def __init__(self, db: AsyncSession):
        self.db = db
        self._user = UserService()
        self._auth = AuthService()
        self._session = SessionService()
```
Services are instantiated in entity constructor with shared db session.

### Transaction Management
- Use SQLAlchemy's `async with db.begin()` for transaction boundaries
- Explicit rollback on workflow failures
- Nested transactions for complex workflows

### Event System
- Events emitted at entity level, not service level
- Event names: `user.registered`, `user.suspended`, `user.deleted`
- Include full context in event payload
- Async event processing

### API Facade Architecture
- Facades create entities with db session
- Permission checks in facade, not entity
- Response shaping based on viewer context
- Consistent error response format

### Workflow Patterns
- Each workflow is a single transaction when possible
- Use saga pattern for distributed operations
- Compensating transactions for rollback
- Async task queuing for external services (email, SMS)

## Dependencies

### Required Features (Must be complete)
- `pattern_stack/features/users/` - User service and models
- `pattern_stack/features/auth/` - Authentication service
- `pattern_stack/features/sessions/` - Session management

### Required Atoms
- `pattern_stack/atoms/events/` - Event system
- `pattern_stack/atoms/security/` - JWT, hashing utilities
- `pattern_stack/atoms/validators/` - Common validators

## Success Metrics

1. **Clean API Surface**: Organisms only interact with API facades
2. **No Direct Service Access**: All operations go through entities
3. **Transaction Integrity**: Multi-service operations are atomic
4. **Event-Driven**: All state changes emit events
5. **Testable**: Each component independently testable
6. **Performance**: Composite operations use efficient queries

## Implementation Order

1. **Phase 1**: Core Entity (Tasks 1-2)
   - Basic entity with service composition
   - Core domain methods

2. **Phase 2**: API Facade (Task 3)
   - Basic CRUD facades
   - Response shaping

3. **Phase 3**: Workflows (Tasks 4-6)
   - Registration workflow
   - Authentication workflow
   - Lifecycle workflows

4. **Phase 4**: Testing (Task 7)
   - Unit tests
   - Integration tests
   - Workflow tests

## Notes

- This epic establishes the pattern for all future entity implementations
- The User entity is the most complex, serving as reference implementation
- Patterns established here will be extracted into base classes for Pattern Stack framework
- Consider performance implications of composite operations early
- Design for horizontal scaling from the start

## References

- [Atomic Architecture v2.1](../.claude/ai-docs/architecture.md)
- [Pattern Stack Framework Design](../docs/patterns/ADR-001-pattern-stack-framework-design.md)
- [Pattern Stack Roadmap](../docs/patterns/pattern-stack-roadmap.md)