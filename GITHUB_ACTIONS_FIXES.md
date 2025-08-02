# GitHub Actions Workflow Fixes Needed

Due to GitHub App permissions, the following fixes need to be manually applied to `.github/workflows/ci.yml`:

## 1. Add Job Timeouts (High Priority)

Add timeout limits to prevent jobs from hanging indefinitely:

```yaml
jobs:
  test:
    name: Test Python ${{ matrix.python-version }}
    runs-on: ubuntu-latest
    timeout-minutes: 15  # Add this line
    
  lint:
    name: Lint and Format
    runs-on: ubuntu-latest
    timeout-minutes: 10  # Add this line
    
  type-check:
    name: Type Check
    runs-on: ubuntu-latest
    timeout-minutes: 10  # Add this line
    
  architecture-check:
    name: Architecture Validation
    runs-on: ubuntu-latest
    timeout-minutes: 10  # Add this line
    
  benchmark:
    name: Performance Benchmarks
    runs-on: ubuntu-latest
    timeout-minutes: 20  # Add this line
```

## 2. Add Coverage Enforcement (Medium Priority)

Update line 63 to enforce 80% coverage requirement:

```yaml
# Current line 63:
- name: Run tests with coverage
  if: steps.check-python.outputs.has-python == 'true'
  run: |
    uv run pytest --cov=pattern_stack --cov-report=xml --cov-report=term --cov-report=html

# Should be:
- name: Run tests with coverage
  if: steps.check-python.outputs.has-python == 'true'
  run: |
    uv run pytest --cov=pattern_stack --cov-report=xml --cov-report=term --cov-report=html --cov-fail-under=80
```

## 3. Optional Enhancements (Low Priority)

### Extract Complex Benchmark Logic
Consider moving the complex benchmark comparison logic (lines 246-272) to a separate script for better maintainability.

### Add Parallel Testing
Add pytest-xdist to CI for parallel test execution:
```yaml
- name: Run tests with coverage
  run: |
    uv run pytest --cov=pattern_stack --cov-report=xml --cov-report=term --cov-report=html --cov-fail-under=80 -n auto
```

## Summary

The most critical fix is adding job timeouts to prevent CI jobs from hanging indefinitely. The coverage enforcement brings CI behavior in line with local testing requirements.