# API Implementation Delegation Specification

## Overview
This document specifies the remaining tasks for completing the API implementation for Pattern Stack (issues #40 and #42). These tasks can be delegated to multiple agents working in parallel.

## Completed Work
The following tracks have been completed and committed:
- ✅ Track 1: EntityAPIBase - Abstract base class for API facades
- ✅ Track 2A: Database & Pagination Dependencies
- ✅ Track 3: UserAPI Facade - Permission-based API with response shaping

## Remaining Tasks

### Track 2B: Auth Dependencies
**Status:** Pending
**Agent:** pattern-stack-developer
**Location:** `pattern_stack/organisms/api/dependencies/auth.py`

#### Requirements:
1. Create FastAPI dependencies for authentication
2. Implement `get_current_user` dependency that:
   - Extracts JWT token from Authorization header
   - Validates token using JWTService from atoms layer
   - Returns authenticated user or raises 401
3. Implement `get_optional_user` dependency that:
   - Same as above but returns None for missing/invalid tokens
4. Implement `require_admin` dependency that:
   - Uses get_current_user
   - Checks if user has admin role
   - Raises 403 if not admin

#### Test Requirements:
- Test file: `pattern_stack/__tests__/organisms/api/test_auth_deps.py`
- Test token extraction from headers
- Test valid/invalid token scenarios
- Test missing token scenarios
- Test admin role validation
- Mock JWTService for unit tests

### Track 4A: User HTTP Endpoints
**Status:** Pending
**Agent:** pattern-stack-developer
**Location:** `pattern_stack/organisms/api/routers/users.py`

#### Requirements:
1. Create FastAPI router for user endpoints
2. Implement endpoints:
   - `GET /users` - List users (admin only)
   - `GET /users/me` - Get current user
   - `GET /users/{user_id}` - Get user by ID
   - `POST /users` - Create user (public)
   - `PUT /users/{user_id}` - Update user (owner/admin)
   - `DELETE /users/{user_id}` - Delete user (owner/admin)
3. Use UserAPI facade for all operations
4. Use auth dependencies for authentication
5. Handle permissions through UserAPI.check_permissions
6. Return shaped responses using UserAPI.shape_response

#### Test Requirements:
- Test file: `pattern_stack/__tests__/organisms/api/test_user_endpoints.py`
- Test all CRUD operations
- Test permission scenarios (owner, admin, other user)
- Test response shaping based on viewer
- Test pagination for list endpoint
- Use TestClient for integration tests

### Track 4B: Auth HTTP Endpoints
**Status:** Pending
**Agent:** pattern-stack-developer
**Location:** `pattern_stack/organisms/api/routers/auth.py`

#### Requirements:
1. Create FastAPI router for auth endpoints
2. Implement endpoints:
   - `POST /auth/login` - Login with email/password
   - `POST /auth/logout` - Logout (invalidate token)
   - `POST /auth/refresh` - Refresh access token
   - `POST /auth/verify` - Verify token validity
3. Use AuthService from features layer
4. Use JWTService from atoms layer
5. Return tokens in response with proper schema

#### Test Requirements:
- Test file: `pattern_stack/__tests__/organisms/api/test_auth_endpoints.py`
- Test successful login flow
- Test invalid credentials
- Test token refresh
- Test logout/blacklisting
- Test token verification
- Mock services for unit tests

### Track 5: Integration & Main App
**Status:** Pending
**Agent:** pattern-stack-developer
**Location:** `pattern_stack/organisms/api/main.py`

#### Requirements:
1. Create main FastAPI application
2. Configure CORS middleware
3. Add authentication middleware
4. Mount routers:
   - `/api/v1/users` - User router
   - `/api/v1/auth` - Auth router
5. Add health check endpoint
6. Configure OpenAPI documentation
7. Set up exception handlers

#### Test Requirements:
- Test file: `pattern_stack/__tests__/organisms/api/test_main.py`
- Test app initialization
- Test middleware configuration
- Test router mounting
- Test health endpoint
- Test OpenAPI generation
- Integration tests for full flow

## Implementation Order

While these tracks can be worked on in parallel, the recommended order for integration is:

1. **Track 2B** (Auth Dependencies) - Required by endpoints
2. **Track 4A & 4B** (Endpoints) - Can be done in parallel after 2B
3. **Track 5** (Integration) - Requires all endpoints to be complete

## Key Architectural Principles

1. **Layered Architecture**: Organisms → Molecules → Features → Atoms
2. **No Cross-Feature Imports**: Features are isolated
3. **Service Composition**: Use UserEntity from molecules layer
4. **Permission-Based Access**: All operations check permissions via UserAPI
5. **Response Shaping**: Fields filtered based on viewer permissions
6. **TDD Approach**: Write tests first, then implementation

## Success Criteria

Each track is complete when:
1. All tests pass with >80% coverage
2. Code passes linting (ruff)
3. Code passes type checking (mypy)
4. Implementation follows architecture rules
5. Documentation strings are complete

## Files to Reference

### Existing Implementations:
- `pattern_stack/molecules/apis/base.py` - EntityAPIBase
- `pattern_stack/molecules/apis/user.py` - UserAPI
- `pattern_stack/molecules/entities/user.py` - UserEntity
- `pattern_stack/features/users/service.py` - UserService
- `pattern_stack/features/auth/service.py` - AuthService
- `pattern_stack/atoms/security/jwt.py` - JWTService

### Test Examples:
- `pattern_stack/__tests__/molecules/apis/test_base.py`
- `pattern_stack/__tests__/molecules/apis/test_user_api.py`
- `pattern_stack/__tests__/organisms/api/test_database_deps.py`
- `pattern_stack/__tests__/organisms/api/test_pagination_deps.py`

## Delegation Commands

For each track, use the pattern-stack-developer agent with the following pattern:

```
Task: Implement [Track Name]
Context: Working on Pattern Stack API implementation (issues #40 and #42)
Reference: DELEGATION_SPEC.md for detailed requirements
Approach: TDD - Write tests first, then implementation
```

## Notes

- All implementations should follow the existing patterns in the codebase
- Use async/await throughout for consistency
- Ensure proper error handling with appropriate HTTP status codes
- Mock external dependencies in unit tests
- Write integration tests for endpoint testing
- Follow the established import patterns (no cross-feature imports)
