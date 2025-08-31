# BE-50 Implementation Learnings

## Overview
BE-50 (Household entity with ActorPattern) was our first implementation to serve as a codegen template. Expected to take 30 minutes, it revealed significant framework gaps and design issues that need addressing before true codegen is possible.

## Framework Issues Discovered

### 1. ActorPattern Was Not Abstract (Fixed)
- **Problem**: ActorPattern had `__tablename__ = "actors"` causing SQLAlchemy mapper conflicts
- **Solution**: Added `__abstract__ = True` to ActorPattern
- **Impact**: ALL patterns must be abstract; concrete implementations only in features
- **Related Issue**: BE-62

### 2. Pattern Configuration Inheritance Broken
- **Problem**: Methods like `_generate_reference_number()` hardcoded values instead of reading Pattern config
- **Example**: Used "ACT" instead of `self.Pattern.reference_prefix`
- **Solution**: Modified to check `hasattr(self, "Pattern")` and read config
- **Impact**: Must verify ALL Pattern config values in ALL patterns
- **Related Issue**: BE-63

### 3. No BaseService Available
- **Expected**: `class HouseholdService(BaseService[Household, HouseholdCreate, HouseholdUpdate])`
- **Reality**: BaseService doesn't exist
- **Impact**: Must implement full CRUD manually in every service
- **Solution Needed**: Create BaseService to avoid repetition

### 4. No Field Defaults in Pattern Configuration
- **Need**: Force `actor_type = "organization"` for all Households
- **Limitation**: No way to set field defaults in Pattern
- **Workaround**: Override `__init__` method
- **Desired**: `Pattern.field_defaults = {"actor_type": "organization"}`
- **Related Issue**: BE-59

### 5. JSON Fields Are Problematic
- **PostgreSQL Issue**: Cannot use LIKE/contains operators on JSON
- **Type Safety**: No validation on profile_data
- **Soft Delete Hack**: Storing deleted flag in JSON is wrong
- **Solution Needed**: Typed profiles with Pydantic schemas
- **Related Issue**: BE-61

## Implementation Deviations from Spec

### Service Layer
- **Spec**: Inherit from BaseService
- **Reality**: Full manual CRUD implementation
- **Added**: Proper error handling, IntegrityError management
- **Excluded**: Activity tracking methods (belong at molecule layer)

### Import Structure
- **Issue**: Relative imports cause TID252 lint errors
- **Solution**: Use absolute imports everywhere
- **Pattern**: `from examples.finance_tracker.features.households.models import Household`

### Package Structure
```python
# Required __init__.py with exports
__all__ = ["Household", "HouseholdCreate", "HouseholdUpdate", "HouseholdResponse", "HouseholdService"]
```

## Testing Discoveries

### TestPatternMixin Required
- **Problem**: Direct pattern instantiation causes SQLAlchemy conflicts
- **Solution**: Use TestPatternMixin for unique table names
```python
class ConcreteTestActor(TestPatternMixin, ActorPattern):
    __tablename__ = "test_actors"
```

### Pattern Config Must Be Complete
- **Problem**: Test patterns don't inherit all config values
- **Solution**: Explicitly set all Pattern config in test classes
```python
class Pattern:
    entity = "test_actor"
    reference_prefix = "TEST"
    track_changes = True  # Must include!
    change_retention = "1095d"  # Must include!
```

## Activity Tracking Insights (BE-60)
- **Discovery**: Activity tracking belongs at molecule layer, not service layer
- **Reason**: Should track business events, not CRUD operations
- **Implementation**: Do NOT expose `record_activity()` in services
- **Future**: Automatic tracking via decorators or event listeners

## Recommendations for Future Implementations

### For BE-51 (FinanceUser) and BE-52 (Account)

1. **Start with the model** - reveals framework issues early
2. **Expect full CRUD implementation** - no BaseService yet
3. **Use absolute imports** everywhere
4. **Test with TestPatternMixin** from the start
5. **Document framework limitations** as TODOs with issue numbers
6. **Don't expose activity tracking** in services
7. **Avoid JSON fields** for known data - add proper columns
8. **Include complete Pattern configuration** in child classes
9. **Verify patterns are abstract** before inheriting
10. **Check Pattern config inheritance** for all values

### Framework Enhancements Needed

1. **BaseService** - Eliminate repetitive CRUD code
2. **Field Defaults** - Allow Pattern.field_defaults configuration
3. **Typed Profiles** - Pydantic schemas for JSON fields
4. **Soft Delete** - Built-in support in BasePattern
5. **Activity Tracking** - Automatic at molecule layer
6. **Pattern Inheritance** - Fix configuration reading

## Commit History Analysis

Our incremental approach revealed issues progressively:
1. `34c8eec`: Model implementation → discovered actor_type forcing issue
2. `8c429c3`: Schemas → straightforward, no issues
3. `9264e61`: Package structure → discovered import requirements
4. `76b7256`: Full implementation → discovered all framework gaps
5. `ad86e41`: Test fixes → discovered testing framework requirements
6. `14da3e4`: Final fixes → Pattern config inheritance issues

## Time Investment
- **Expected**: 30 minutes
- **Actual**: ~4 hours
- **Reason**: Framework gaps, testing issues, pattern inheritance problems

## Conclusion
BE-50 successfully created a template for ActorPattern entities but exposed that Pattern Stack needs significant framework enhancements before true codegen is feasible. The implementation serves as both a template and a roadmap for framework improvements.
