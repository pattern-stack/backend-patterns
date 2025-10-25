# Linear Project: Field Abstraction Enhancement

## Project Details
- **Name**: Field Abstraction Enhancement
- **Team**: BE (backend-patterns)
- **Start Date**: September 2025
- **Target**: Q1 2025

## Project Description
Expand and standardize the Field class abstraction to become the primary way developers define model attributes in Pattern Stack. This eliminates the need for SQLAlchemy knowledge and provides a clean, progressive enhancement path from simple to complex field definitions.

## Project Structure

### 🎯 Milestone 1: Core Field Enhancements (Week 1)
**Goal**: Extend Field class with essential SQLAlchemy features

#### BE-100: Add Index Support to Field Class
- **Type**: Feature
- **Priority**: P1
- **Estimate**: 3 points
- **Description**: Add `index` parameter to Field class
- **Acceptance Criteria**:
  - [ ] Add index parameter to Field.__init__
  - [ ] Generate Index declarations in to_column()
  - [ ] Support composite indexes via class Meta
  - [ ] Tests for indexed fields
  - [ ] Update Field documentation

#### BE-101: Field Documentation System
- **Type**: Feature
- **Priority**: P1
- **Estimate**: 5 points
- **Description**: Support both inline and external schema documentation
- **Acceptance Criteria**:
  - [ ] Add `comment` parameter for inline docs
  - [ ] Design YAML schema format (dbt-style)
  - [ ] Implement Pattern.schema_file configuration
  - [ ] Schema loader and validator
  - [ ] Tests for both documentation styles
  - [ ] Example YAML schema files

#### BE-102: Server-Side Defaults
- **Type**: Feature
- **Priority**: P1
- **Estimate**: 2 points
- **Description**: Support database-computed defaults
- **Acceptance Criteria**:
  - [ ] Add `server_default` parameter
  - [ ] Handle SQL expressions (CURRENT_TIMESTAMP, gen_random_uuid())
  - [ ] Support database sequences
  - [ ] Tests with PostgreSQL functions
  - [ ] Documentation with examples

#### BE-103: Update Triggers
- **Type**: Feature
- **Priority**: P2
- **Estimate**: 2 points
- **Description**: Enable automatic field updates on row changes
- **Acceptance Criteria**:
  - [ ] Add `onupdate` parameter
  - [ ] Support SQL expressions
  - [ ] Support Python callables
  - [ ] Tests for updated_at fields
  - [ ] Documentation with timestamp examples

---

### 🔄 Milestone 2: Pattern Migration (Week 2)
**Goal**: Migrate all core patterns to use Field consistently

#### BE-104: Migrate CatalogPattern to Field
- **Type**: Refactor
- **Priority**: P1
- **Estimate**: 3 points
- **Description**: Convert CatalogPattern from mapped_column to Field
- **Acceptance Criteria**:
  - [ ] Replace all mapped_column usage
  - [ ] Maintain backward compatibility
  - [ ] Update all CatalogPattern tests
  - [ ] Performance validation
  - [ ] Update examples

#### BE-105: Migrate ActorPattern to Field
- **Type**: Refactor
- **Priority**: P1
- **Estimate**: 3 points
- **Description**: Convert ActorPattern to Field abstraction
- **Acceptance Criteria**:
  - [ ] Convert display_name, actor_type fields
  - [ ] Migrate validation logic
  - [ ] Update ActorPattern tests
  - [ ] Ensure mixin compatibility
  - [ ] Update documentation

#### BE-106: Migrate EventPattern to Field
- **Type**: Refactor
- **Priority**: P2
- **Estimate**: 3 points
- **Description**: Convert EventPattern state fields to Field
- **Acceptance Criteria**:
  - [ ] Convert state fields with choices
  - [ ] Maintain transition logic
  - [ ] Update EventPattern tests
  - [ ] Validate state machine behavior
  - [ ] Update examples

#### BE-107: Migrate RelationalPattern to Field
- **Type**: Refactor
- **Priority**: P2
- **Estimate**: 5 points
- **Description**: Handle relationship fields with Field abstraction
- **Acceptance Criteria**:
  - [ ] Design relationship field approach
  - [ ] Convert foreign key fields
  - [ ] Handle cascade options
  - [ ] Update RelationalPattern tests
  - [ ] Documentation for relationships

---

### 📚 Milestone 3: Field Type Library (Week 3)
**Goal**: Create pre-configured field types for common patterns

#### BE-108: Common Field Types
- **Type**: Feature
- **Priority**: P2
- **Estimate**: 5 points
- **Description**: Create library of common field types
- **Deliverables**:
  - [ ] EmailField with validation
  - [ ] PhoneField with format validation
  - [ ] URLField with URL validation
  - [ ] MoneyField with Decimal precision
  - [ ] PercentageField with 0-100 validation
  - [ ] Tests for all field types
  - [ ] Documentation with examples

#### BE-109: Timestamp Field Types
- **Type**: Feature
- **Priority**: P1
- **Estimate**: 2 points
- **Description**: Specialized timestamp fields
- **Deliverables**:
  - [ ] CreatedAtField with server default
  - [ ] UpdatedAtField with onupdate trigger
  - [ ] DeletedAtField for soft deletes
  - [ ] TimestampMixin using Field types
  - [ ] Tests and documentation

#### BE-110: Reference Field Types
- **Type**: Feature
- **Priority**: P2
- **Estimate**: 3 points
- **Description**: Auto-generated reference fields
- **Deliverables**:
  - [ ] ReferenceField with prefix support
  - [ ] UUIDField with auto-generation
  - [ ] SlugField for URL-safe identifiers
  - [ ] Integration with ReferenceNumberMixin
  - [ ] Tests and examples

---

### 🚀 Milestone 4: Developer Experience (Week 4+)
**Goal**: Enhance DX with advanced features

#### BE-111: Custom Validators Integration
- **Type**: Feature
- **Priority**: P3
- **Estimate**: 5 points
- **Description**: Connect Field to existing validator system
- **Acceptance Criteria**:
  - [ ] Add `validator` parameter to Field
  - [ ] Support callable validators
  - [ ] Async validator support
  - [ ] Integration with atoms.validators
  - [ ] Tests with complex validation
  - [ ] Documentation

#### BE-112: Type Annotation Auto-Conversion
- **Type**: Feature
- **Priority**: P3
- **Estimate**: 8 points
- **Description**: Auto-convert simple annotations to Fields
- **Acceptance Criteria**:
  - [ ] Detect type annotations in __init_subclass__
  - [ ] Convert `name: str` to Field(str, required=True)
  - [ ] Handle Optional[] types
  - [ ] Support default values
  - [ ] Extensive tests
  - [ ] Migration guide

#### BE-113: Field Migration CLI Tool
- **Type**: Tool
- **Priority**: P3
- **Estimate**: 5 points
- **Description**: Automated migration from mapped_column to Field
- **Acceptance Criteria**:
  - [ ] AST-based code parser
  - [ ] Pattern detection for mapped_column
  - [ ] Automated Field conversion
  - [ ] Dry-run mode
  - [ ] Tests with real patterns
  - [ ] CLI integration

---

## Success Metrics
- [ ] 100% of core patterns using Field abstraction
- [ ] Zero SQLAlchemy imports needed in user code
- [ ] 90%+ test coverage for Field system
- [ ] Documentation complete with 10+ examples
- [ ] Migration guide for existing projects

## Dependencies
- PostgreSQL for testing server-side features
- SQLAlchemy 2.0+ for core functionality
- PyYAML for schema file support

## Risks & Mitigations
1. **Risk**: Breaking changes to existing patterns
   - **Mitigation**: Maintain backward compatibility layer

2. **Risk**: Performance regression
   - **Mitigation**: Benchmark before/after migration

3. **Risk**: Complex edge cases in Field conversion
   - **Mitigation**: Incremental migration with thorough testing

## Notes
- Priority on developer experience and clean API
- External schema files (BE-101) align with data engineering best practices
- Consider future GraphQL schema generation from Field definitions
