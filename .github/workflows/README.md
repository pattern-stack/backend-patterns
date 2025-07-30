# Pattern Stack CI/CD

This directory contains the GitHub Actions workflows for the Pattern Stack framework.

## Workflows

### CI Pipeline (`ci.yml`)

The main CI pipeline runs on all pull requests and pushes to main/develop branches.

#### Jobs:

1. **Test** - Runs the test suite with coverage on Python 3.11 and 3.12
   - Uses `uv` for fast dependency installation
   - Generates coverage reports
   - Uploads to Codecov

2. **Lint** - Runs code quality checks
   - Uses `ruff` for linting and formatting
   - Ensures code style consistency

3. **Type Check** - Runs static type checking
   - Uses `mypy` for type validation
   - Ensures type safety

4. **Architecture Check** - Validates atomic architecture
   - Ensures layer boundaries are respected
   - Prevents architecture violations

## Local Development

To run the same checks locally:

```bash
# Install dependencies with uv
make install-dev

# Run all tests
make test

# Run linting
make lint

# Run type checking
make type-check

# Run all quality checks
make quality-check
```

## Performance Benchmarking

Performance benchmarks are tracked to prevent regressions:

```bash
# Run benchmarks locally
make test-benchmark
```

## Pre-commit Hooks

Install pre-commit hooks to run checks before each commit:

```bash
make pre-commit-install
```