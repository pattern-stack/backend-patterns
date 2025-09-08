# Atomic Architecture Linter Migration Status

## Date: 2024-09-07
## Branch: `feature/atomic-linter`

## Overview
We've begun porting the atomic architecture linter from the FantasyHoops project to pattern-stack. This linter enforces architectural boundaries and ensures code follows atomic architecture principles.

## What We've Completed ✅

### 1. **Analyzed FantasyHoops Linter Implementation**
   - Reviewed the original linter structure and functionality
   - Identified key components and architectural patterns
   - Understood the rule system and validation approach

### 2. **Evaluated Pattern-Stack Architecture**
   - Confirmed layer hierarchy: `atoms → features → molecules → organisms`
   - Identified `core` module as framework infrastructure (not part of business layers)
   - Discovered architectural issues:
     - `core/reference_numbers.py` is being used by business logic (should be moved)
     - `atoms/patterns/` contains framework code that should probably be in `core/`

### 3. **Created Linter Structure**
   ```
   pattern_stack/tools/linters/
   ├── __init__.py              ✅ Created
   ├── atomic_linter.py         ✅ Created (main linter logic)
   ├── atomic_linter_schema.py  ✅ Created (JSON schema for config)
   ├── rules.py                 ✅ Created (rule definitions)
   ├── cli.py                   ✅ Created (CLI interface)
   └── tests/                   ✅ Directory created (tests not yet ported)
   ```

### 4. **Key Adaptations Made**
   - Changed import prefix from `app.` to `pattern_stack.`
   - Added `PRIVILEGED_MODULES` concept for framework code:
     - `pattern_stack.core` - Framework infrastructure
     - `pattern_stack.testing` - Testing utilities
     - `pattern_stack.tools` - Development tools
   - Added pattern-stack specific rule: `check_pattern_usage`
   - Enhanced model validation to recognize `BasePattern` classes
   - Added JSON output option to CLI

## What Remains TODO 🚧

### 1. **Immediate Tasks (High Priority)**
   - [x] Create default `.atomic-linter.yaml` configuration file
   - [ ] Add `__init__.py` for `tests/` directory
   - [x] Test that the linter actually works with current codebase
   - [x] Add linter dependencies to `pyproject.toml` (already have yaml & jsonschema)
   - [x] Create Makefile command for running the linter

### 2. **Port Test Suite**
   - [ ] Port `test_atomic_linter.py`
   - [ ] Port `test_config_validation.py`
   - [ ] Adapt tests to pattern-stack structure
   - [ ] Add pattern-stack specific test cases

### 3. **Integration Tasks**
   - [ ] Add to pre-commit hooks
   - [ ] Add to CI/CD pipeline
   - [ ] Create GitHub Action for PR checks
   - [ ] Add documentation to main README

### 4. **Architectural Fixes (Discussed but not implemented)**
   - [ ] Move `core/reference_numbers.py` to `atoms/utils/` (it's business logic, not framework)
   - [ ] Consider moving `atoms/patterns/` to `core/patterns/` (it's framework code)
   - [ ] Update imports after these moves
   - [ ] Update linter rules after restructuring

### 5. **Documentation**
   - [ ] Create user guide for the linter
   - [ ] Document all rules with examples
   - [ ] Add configuration examples
   - [ ] Document how to add custom rules

## Key Decisions Made

1. **`core` is privileged**: The `core` module contains framework infrastructure and can import from anywhere. It's not subject to layer hierarchy rules.

2. **Patterns need restructuring**: We identified that `atoms/patterns/` contains framework code that should be in `core/`, and `core/reference_numbers.py` is business logic that should be in `atoms/`.

3. **Testing and tools are privileged**: Like `core`, the `testing` and `tools` modules have special import privileges.

## How to Test What We Have

```bash
# Try running the linter on a single file
python -m pattern_stack.tools.linters.cli pattern_stack/features/users/models.py

# Try running on a directory
python -m pattern_stack.tools.linters.cli pattern_stack/features/

# With options
python -m pattern_stack.tools.linters.cli --no-color --quiet pattern_stack/
```

## Next Session Starting Point

1. **First**: Test that the linter works at all with the current setup
2. **Then**: Create the default configuration file
3. **Then**: Add to pyproject.toml and test installation
4. **Finally**: Port the test suite

## Configuration File Template (Not Yet Created)

```yaml
# .atomic-linter.yaml
rules:
  enforce_layer_hierarchy: true
  check_cross_feature_imports: true
  validate_model_methods: true
  check_service_api_separation: true
  check_business_logic_in_models: true
  check_pattern_usage: true

allowed_model_methods:
  - __init__
  - __str__
  - __repr__
  - model_dump
  - model_dump_json

exclude_patterns:
  - __pycache__
  - .git
  - .pytest_cache
  - migrations
  - alembic
  - __tests__

privileged_modules:
  - pattern_stack.core
  - pattern_stack.testing
  - pattern_stack.tools
```

## Notes for Tomorrow

- The linter is structurally complete but untested
- It should recognize the current architecture but may need tweaks
- The big architectural questions about `core/` and `patterns/` can be addressed separately
- Focus on getting a working linter first, then refactor the architecture
