# Migration Q&A Template

Use this template to gather requirements before starting any component migration.

## Component Information

**Component Name:** _______________
**Source Project:** _______________
**Source File Path:** _______________
**Migration Date:** _______________
**Migrated By:** _______________

## 1. Component Classification

### Q: What is the primary responsibility of this component?
**A:** _________________________________

### Q: Which Atomic Architecture layer does this belong to?
- [ ] **Atoms** - Infrastructure, utilities, no business logic
- [ ] **Features** - Domain models and data services
- [ ] **Molecules** - Business logic orchestration
- [ ] **Organisms** - HTTP/API endpoints

### Q: What type of component is this?
- [ ] Model (data structure)
- [ ] Service (business operations)
- [ ] Utility (helper functions)
- [ ] Workflow (multi-step process)
- [ ] Entity (domain object with behavior)
- [ ] API Endpoint
- [ ] Configuration
- [ ] Other: _______________

## 2. Dependencies Analysis

### Q: List all imports from the source file:
```python
# Paste imports here
```

### Q: Which dependencies are already in Pattern Stack?
- [ ] _______________
- [ ] _______________
- [ ] _______________

### Q: Which dependencies need to be migrated first?
- [ ] _______________
- [ ] _______________
- [ ] _______________

### Q: Which are external packages (pip/uv)?
- [ ] _______________
- [ ] _______________
- [ ] _______________

## 3. Domain-Specific Code

### Q: What domain-specific terms need to be generalized?
| Domain Term | Generic Replacement |
|-------------|-------------------|
| __________ | _________________ |
| __________ | _________________ |
| __________ | _________________ |

### Q: What hardcoded values should become configurable?
| Hardcoded Value | Configuration Key |
|----------------|------------------|
| _____________ | _______________ |
| _____________ | _______________ |
| _____________ | _______________ |

### Q: Are there any business rules that should be extracted?
**A:** _________________________________

## 4. Testing Strategy

### Q: What types of tests are needed?
- [ ] Unit tests
- [ ] Integration tests (database)
- [ ] API tests
- [ ] Performance tests
- [ ] Other: _______________

### Q: What are the main test scenarios?
1. Happy path: _______________
2. Error case: _______________
3. Edge case: _______________
4. Validation: _______________

### Q: What's the target test coverage?
- [ ] 90% (minimum)
- [ ] 95%
- [ ] 100%

### Q: Are there any existing tests to migrate?
**A:** _________________________________

## 5. Integration Points

### Q: How will other components use this?
**A:** _________________________________

### Q: What interfaces/protocols are needed?
```python
# Define protocols here
```

### Q: Are there backward compatibility concerns?
**A:** _________________________________

### Q: What configuration options should be exposed?
- [ ] _______________
- [ ] _______________
- [ ] _______________

## 6. Database Considerations

### Q: Does this component interact with the database?
- [ ] Yes - Continue below
- [ ] No - Skip this section

### Q: What database operations are performed?
- [ ] Create
- [ ] Read
- [ ] Update
- [ ] Delete
- [ ] Complex queries
- [ ] Transactions

### Q: Are there any migrations needed?
**A:** _________________________________

### Q: What indexes might improve performance?
**A:** _________________________________

## 7. Security Considerations

### Q: Does this component handle sensitive data?
- [ ] Yes - Specify: _______________
- [ ] No

### Q: What authentication/authorization is required?
- [ ] Public access
- [ ] Authenticated users only
- [ ] Role-based access
- [ ] Custom permissions: _______________

### Q: Are there any security best practices to follow?
**A:** _________________________________

## 8. Performance Considerations

### Q: Are there any performance-critical operations?
**A:** _________________________________

### Q: Should any operations be cached?
**A:** _________________________________

### Q: Are there any rate limiting requirements?
**A:** _________________________________

## 9. Documentation Needs

### Q: What documentation is needed?
- [ ] API documentation
- [ ] Usage examples
- [ ] Architecture decisions
- [ ] Migration notes
- [ ] Configuration guide

### Q: Are there any complex algorithms to document?
**A:** _________________________________

## 10. Migration Risks

### Q: What could go wrong during migration?
1. _______________
2. _______________
3. _______________

### Q: How can we mitigate these risks?
1. _______________
2. _______________
3. _______________

### Q: Is there a rollback plan?
**A:** _________________________________

## Migration Checklist

### Pre-Migration
- [ ] All questions above answered
- [ ] Dependencies identified and available
- [ ] Target location confirmed
- [ ] Test strategy defined

### During Migration
- [ ] Tests written first (TDD)
- [ ] Domain-specific code removed
- [ ] Proper error handling added
- [ ] Type hints added
- [ ] Docstrings added

### Post-Migration
- [ ] All tests passing
- [ ] >90% test coverage
- [ ] Linting passes
- [ ] Type checking passes
- [ ] Architecture validation passes
- [ ] Documentation updated
- [ ] PR created with proper description

## Sign-off

**Developer:** _______________ **Date:** _______________
**Reviewer:** _______________ **Date:** _______________

## Notes

_Additional notes, decisions, or considerations:_

_______________________________________________
_______________________________________________
_______________________________________________