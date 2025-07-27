# Code Migration Workflow for Pattern Stack (v2)

## Overview

This document outlines the standardized process for migrating code from domain-specific applications (like FantasyHoops) to the Pattern Stack framework. **The first and most critical step is establishing a robust CI/CD pipeline** that ensures code quality, test coverage, and performance benchmarks.

## Phase 0: CI/CD Pipeline Setup (MANDATORY FIRST STEP)

Before ANY code migration begins, the CI/CD pipeline must be established and verified.

### GitHub Actions CI Configuration

Create `.github/workflows/ci.yml`:

```yaml
name: Pattern Stack CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Install uv
      uses: astral-sh/setup-uv@v3
      
    - name: Set up Python
      uses: actions/setup-python@v5
      with:
        python-version: '3.11'
        
    - name: Install dependencies
      run: |
        uv pip install -e ".[dev]"
        
    - name: Run tests with coverage
      run: |
        make test
        
    - name: Check coverage threshold
      run: |
        coverage report --fail-under=80
        
    - name: Upload coverage reports
      uses: codecov/codecov-action@v3
      
  code-quality:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Install uv
      uses: astral-sh/setup-uv@v3
      
    - name: Install dependencies
      run: |
        uv pip install -e ".[dev]"
        
    - name: Run Ruff
      run: make lint
      
    - name: Run MyPy
      run: make typecheck
      
    - name: Run Atomic Architecture Validator
      run: make atomic-lint
      
  performance-regression:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v4
      with:
        fetch-depth: 0  # Need full history for comparison
        
    - name: Checkout main branch
      run: |
        git checkout main
        
    - name: Install dependencies (main)
      run: |
        uv pip install -e ".[dev]"
        
    - name: Run performance benchmarks (main)
      run: |
        pytest tests/ -m performance_benchmark --benchmark-json=main-benchmarks.json
        
    - name: Checkout PR branch
      run: |
        git checkout ${{ github.head_ref }}
        
    - name: Install dependencies (PR)
      run: |
        uv pip install -e ".[dev]"
        
    - name: Run performance benchmarks (PR)
      run: |
        pytest tests/ -m performance_benchmark --benchmark-json=pr-benchmarks.json
        
    - name: Compare benchmarks
      run: |
        python -m pytest_benchmark compare main-benchmarks.json pr-benchmarks.json --fail-if-regression
```

### Performance Benchmark System

#### 1. Create Performance Benchmark Decorator

```python
# pattern_stack/testing/benchmarks.py
import time
import functools
from typing import Callable, TypeVar, Dict, Any, Optional, Literal
import pytest
import statistics

F = TypeVar('F', bound=Callable[..., Any])

class PerformanceMetric:
    """Container for performance metrics."""
    
    def __init__(
        self,
        name: str,
        value: float,
        unit: str = "seconds",
        direction: Literal["lower_is_better", "higher_is_better"] = "lower_is_better"
    ):
        self.name = name
        self.value = value
        self.unit = unit
        self.direction = direction
    
    def is_regression(self, baseline: float, threshold: float = 0.1) -> bool:
        """Check if this metric represents a regression from baseline."""
        if self.direction == "lower_is_better":
            return self.value > baseline * (1 + threshold)
        else:
            return self.value < baseline * (1 - threshold)

def performance_benchmark(
    name: Optional[str] = None,
    iterations: int = 100,
    warmup_iterations: int = 10,
    metric: Literal["time", "custom"] = "time",
    direction: Literal["lower_is_better", "higher_is_better"] = "lower_is_better"
):
    """Decorator to mark and measure performance benchmarks.
    
    Args:
        name: Benchmark name (defaults to function name)
        iterations: Number of iterations to run
        warmup_iterations: Number of warmup iterations
        metric: Type of metric to collect
        direction: Whether lower or higher values are better
    
    Example:
        @performance_benchmark(iterations=1000)
        def test_password_hashing_performance():
            hash_password("test_password")
            
        @performance_benchmark(metric="custom", direction="higher_is_better")
        def test_compression_ratio():
            return {"ratio": compressed_size / original_size}
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Warmup
            for _ in range(warmup_iterations):
                func(*args, **kwargs)
            
            if metric == "time":
                # Time-based benchmark
                times = []
                for _ in range(iterations):
                    start = time.perf_counter()
                    result = func(*args, **kwargs)
                    elapsed = time.perf_counter() - start
                    times.append(elapsed)
                
                # Calculate statistics
                avg_time = statistics.mean(times)
                std_dev = statistics.stdev(times) if len(times) > 1 else 0
                
                # Store benchmark result
                benchmark_result = PerformanceMetric(
                    name=name or func.__name__,
                    value=avg_time,
                    unit="seconds",
                    direction=direction
                )
                
                # Attach to pytest report
                if hasattr(pytest, 'benchmark_results'):
                    pytest.benchmark_results.append(benchmark_result)
                
                return result
            
            else:  # custom metric
                # Run once and expect a dict with metric values
                result = func(*args, **kwargs)
                
                if isinstance(result, dict) and 'metric' in result:
                    benchmark_result = PerformanceMetric(
                        name=name or func.__name__,
                        value=result['metric'],
                        unit=result.get('unit', 'score'),
                        direction=direction
                    )
                    
                    if hasattr(pytest, 'benchmark_results'):
                        pytest.benchmark_results.append(benchmark_result)
                
                return result
        
        # Mark for pytest
        wrapper = pytest.mark.performance_benchmark(wrapper)
        return wrapper
    
    return decorator
```

#### 2. Example Performance Benchmark Tests

```python
# tests/benchmarks/test_auth_performance.py
from pattern_stack.testing.benchmarks import performance_benchmark
from pattern_stack.atoms.security.hashing import hash_password, verify_password

class TestAuthPerformance:
    """Performance benchmarks for authentication operations."""
    
    @performance_benchmark(
        name="password_hashing",
        iterations=50,  # Fewer iterations for expensive operations
        warmup_iterations=5
    )
    def test_password_hashing_performance(self):
        """Benchmark password hashing speed."""
        # This ensures bcrypt performance doesn't regress
        hash_password("test_password_123!")
    
    @performance_benchmark(
        name="token_generation",
        iterations=1000
    )
    def test_jwt_token_generation(self):
        """Benchmark JWT token generation."""
        from pattern_stack.features.auth.service import AuthService
        service = AuthService()
        service.create_access_token(user_id=uuid4())

# tests/benchmarks/test_database_performance.py
class TestDatabasePerformance:
    """Performance benchmarks for database operations."""
    
    @performance_benchmark(
        name="user_query_performance",
        iterations=100
    )
    async def test_user_lookup_performance(self, db_session):
        """Benchmark user lookup by email."""
        from pattern_stack.features.users.service import UserService
        service = UserService()
        await service.get_by_email(db_session, "test@example.com")
    
    @performance_benchmark(
        name="bulk_insert_performance",
        metric="custom",
        direction="higher_is_better"
    )
    async def test_bulk_insert_performance(self, db_session):
        """Benchmark bulk insert operations."""
        start = time.time()
        # Insert 1000 records
        for i in range(1000):
            # ... insert logic ...
        elapsed = time.time() - start
        
        # Return records per second
        return {"metric": 1000 / elapsed, "unit": "records/second"}
```

### Local CI Verification

Before pushing to GitHub, developers MUST verify CI passes locally:

```bash
# Run all CI checks locally
make ci-local

# Which runs:
# 1. All tests with coverage
make test && coverage report --fail-under=80

# 2. Code quality checks
make quality-check  # Runs lint, typecheck, atomic-lint

# 3. Performance benchmarks
pytest tests/ -m performance_benchmark --benchmark-only

# 4. Performance regression check (if on feature branch)
git checkout main
pytest tests/ -m performance_benchmark --benchmark-json=main-benchmarks.json
git checkout -
pytest tests/ -m performance_benchmark --benchmark-json=current-benchmarks.json
pytest-benchmark compare main-benchmarks.json current-benchmarks.json
```

### Makefile Updates

Add these targets to the Makefile:

```makefile
# CI/CD targets
ci-local: test coverage-check quality-check benchmark-check
	@echo "All CI checks passed locally!"

coverage-check:
	$(PYTHON) -m coverage report --fail-under=80

benchmark-run:
	$(PYTHON) -m pytest tests/ -m performance_benchmark --benchmark-only

benchmark-compare:
	@echo "Comparing benchmarks with main branch..."
	git stash
	git checkout main
	$(PYTHON) -m pytest tests/ -m performance_benchmark --benchmark-json=main-benchmarks.json --benchmark-only
	git checkout -
	git stash pop
	$(PYTHON) -m pytest tests/ -m performance_benchmark --benchmark-json=current-benchmarks.json --benchmark-only
	$(PYTHON) -m pytest-benchmark compare main-benchmarks.json current-benchmarks.json

performance-regression: benchmark-compare
	@echo "Performance regression check complete"
```

## Phase 1: Component Migration (After CI/CD is Live)

Only after CI/CD is fully operational and all checks are green should code migration begin.

### Pre-Migration Checklist (Updated)

Before migrating ANY component:

- [ ] CI/CD pipeline is green on main branch
- [ ] All existing tests pass with >80% coverage
- [ ] Performance benchmarks established for critical paths
- [ ] Local CI verification passes (`make ci-local`)

### Component Classification

[Previous content remains the same...]

### Migration Workflow Steps (Updated)

#### Step 1: Create Migration Branch
```bash
# Start from a green main branch
git checkout main
git pull origin main
make ci-local  # Verify clean starting point
git checkout -b migrate-{component-name}
```

#### Step 4: Write Tests First (Updated)

Include performance benchmarks for critical components:

```python
# tests/{layer}/{module}/test_{component}.py
import pytest
from pattern_stack.testing.benchmarks import performance_benchmark
from tests.base import BaseServiceTest

class Test{ComponentName}:
    """Tests for {component_name}."""
    
    def test_{method}_success(self):
        """Test successful {method} operation."""
        pass
    
    def test_{method}_validation_error(self):
        """Test {method} with invalid input."""
        pass
    
    @performance_benchmark(
        name="{component}_{critical_operation}",
        iterations=100
    )
    def test_{critical_operation}_performance(self):
        """Benchmark {critical_operation} performance."""
        # Add performance-critical operation test
        pass
```

#### Step 7: Test Coverage (Updated)

```bash
# 1. Run tests with coverage
make test

# 2. Verify coverage meets threshold
make coverage-check  # Must be >80%

# 3. Run performance benchmarks
make benchmark-run

# 4. Check for performance regressions
make performance-regression
```

### Quality Gates (Updated)

Each migration must pass these quality gates before merging:

1. **Code Quality**
   - [ ] Passes `make lint`
   - [ ] Passes `make typecheck`
   - [ ] Passes `make atomic-lint`

2. **Test Coverage**
   - [ ] Overall test coverage > 80%
   - [ ] New code coverage > 90%
   - [ ] All tests pass

3. **Performance**
   - [ ] Performance benchmarks added for critical paths
   - [ ] No performance regressions detected
   - [ ] Benchmark variance within acceptable range

4. **Architecture**
   - [ ] No architecture violations
   - [ ] Follows layer dependencies
   - [ ] No cross-feature imports

5. **CI/CD**
   - [ ] GitHub Actions CI passes
   - [ ] All status checks green
   - [ ] Performance comparison shows no regression

### Component-Specific Performance Benchmarks

#### Auth Components
- Password hashing (must complete in <200ms)
- Token generation (must complete in <10ms)
- Token validation (must complete in <5ms)

#### Database Operations
- Single entity fetch (<10ms)
- Bulk operations (>100 records/second)
- Complex queries (<50ms)

#### API Operations
- Response time (<100ms for simple endpoints)
- Throughput (>100 requests/second)

### Migration Tracking (Updated)

Track migrations in Linear with this template:

```
Title: Migrate {component_name} from {source}
Description:
- Component: {component_name}
- Source: {source_project}
- Target Layer: {atoms|features|molecules|organisms}
- Dependencies: {list any dependencies}
- Performance Benchmarks: {list critical operations benchmarked}

Acceptance Criteria:
- [ ] Code migrated and generalized
- [ ] Tests written with >90% coverage for new code
- [ ] Performance benchmarks established
- [ ] No performance regressions
- [ ] All quality checks pass
- [ ] CI/CD pipeline green
- [ ] PR approved and merged
```

## Conclusion

By establishing CI/CD and performance benchmarking FIRST, we ensure:
- Every migration maintains quality standards
- Performance doesn't degrade over time
- Tests remain comprehensive and meaningful
- The codebase stays maintainable

No code should be migrated until the CI/CD pipeline is fully operational and validating all quality gates.