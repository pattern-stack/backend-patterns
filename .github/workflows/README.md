# Pattern Stack CI/CD

This directory contains the GitHub Actions workflows for the Pattern Stack framework.

## Running CI Locally - Exact GitHub Actions Replication

### Quick Start (Single Command)

```bash
# Run the EXACT same CI pipeline that runs on GitHub Actions
make ci-docker
```

This single command will:
1. Build a Docker container matching GitHub Actions Ubuntu environment
2. Install the same Python version with all dependencies
3. Run all CI checks in the exact same order as GitHub Actions
4. Show the same output format as you'd see in GitHub

### Test Multiple Python Versions (Like GitHub Matrix)

```bash
# Test on both Python 3.11 and 3.12 (mimics GitHub Actions matrix strategy)
make ci-docker-matrix
```

## Workflows

### CI Pipeline (`ci.yml`)

The main CI pipeline runs on all pull requests and pushes to main/develop branches.

#### Jobs:

1. **Test** - Runs the test suite with coverage on Python 3.11 and 3.12
   - Uses `uv` for fast dependency installation
   - Generates coverage reports in XML, terminal, and HTML formats
   - 80% coverage threshold enforced

2. **Lint** - Runs code quality checks
   - Uses `ruff` for linting and formatting
   - Ensures code style consistency

3. **Type Check** - Runs static type checking
   - Uses `mypy` for type validation
   - Ensures type safety

4. **Architecture Check** - Validates atomic architecture
   - Ensures layer boundaries are respected
   - Prevents architecture violations

5. **Benchmark** (PRs only) - Performance benchmarking
   - Compares performance against main branch
   - Detects performance regressions

## Local Development Options

### Option 1: Docker CI (Exactly Matches GitHub Actions)

```bash
# Run complete CI pipeline in Docker
make ci-docker

# Open shell in CI container for debugging
make ci-docker-shell

# Clean up Docker CI resources
make ci-docker-clean
```

### Option 2: Local CI (Without Docker)

```bash
# Run all CI checks locally
make ci

# Or run the same tests as CI
make test-ci

# Run individual checks
make lint          # Linting only
make type-check    # Type checking only
make validate      # Architecture validation only
make test          # Tests with 80% coverage requirement
```

## Debugging CI Failures

If CI fails on GitHub but passes locally:

1. Use Docker CI for exact replication:
   ```bash
   make ci-docker-shell
   # Inside container:
   ci-runner  # Run full pipeline
   ```

2. Check for environment differences:
   - Python version (3.11 vs 3.12)
   - Line endings (CRLF vs LF)
   - File permissions
   - Case sensitivity

## Performance Benchmarking

```bash
# Run benchmarks locally
make test-benchmark

# Run benchmarks in Docker CI environment
docker-compose -f docker-compose.ci.yml run --rm -e RUN_BENCHMARKS=true ci-runner
```

## Pre-commit Hooks

Install pre-commit hooks to run checks before each commit:

```bash
make pre-commit-install
```