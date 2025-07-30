# CI/CD Infrastructure Documentation

This directory contains documentation for the Pattern Stack CI/CD infrastructure.

## Overview

The Pattern Stack project uses GitHub Actions for continuous integration and deployment, with a comprehensive set of quality checks to ensure code consistency and architectural integrity.

## Documentation

- [Branch Protection Rules](./branch-protection-rules.md) - Guidelines for configuring GitHub branch protection
- CI/CD Workflow - Detailed explanation of the GitHub Actions pipeline (see `.github/workflows/ci.yml`)

## Quick Start

### Local Development

1. Install pre-commit hooks:
   ```bash
   make pre-commit-install
   ```

2. Run all CI checks locally:
   ```bash
   make ci
   ```

3. Run individual checks:
   ```bash
   make lint          # Run linting
   make type-check    # Run type checking
   make validate      # Run architecture validation
   make test          # Run tests with coverage
   ```

### CI Pipeline

The CI pipeline automatically runs on:
- All pushes to `main` and `develop` branches
- All pull requests targeting `main` or `develop`

#### Jobs

1. **Test** - Runs full test suite on Python 3.11 and 3.12
2. **Lint** - Checks code style and formatting with Ruff
3. **Type Check** - Validates type annotations with mypy
4. **Architecture Check** - Ensures Atomic Architecture boundaries
5. **Benchmark** - Performance regression testing (PRs only)
6. **CI Success** - Meta-job that ensures all checks pass

### Pre-commit Hooks

The following checks run automatically before commits:
- Code formatting
- Trailing whitespace removal
- YAML/JSON/TOML validation
- Large file detection
- Merge conflict detection
- Private key detection

Architecture validation runs on pre-push to catch violations before CI.

### Architecture Validation

The project enforces Atomic Architecture patterns:

```
atoms/ → features/ → molecules/ → organisms/
```

Run validation locally:
```bash
python -m pattern_stack.cli.validate --verbose
```

### Performance Benchmarking

Performance benchmarks run automatically on pull requests and compare against the main branch baseline:

```bash
make test-benchmark
```

Results are posted to the PR summary for easy review.

## Troubleshooting

If CI checks fail:

1. **Linting errors**: Run `make format` to auto-fix
2. **Type errors**: Check mypy output with `make type-check`
3. **Architecture violations**: Run `make validate` to see details
4. **Test failures**: Run `make test` locally to debug
5. **Coverage below 80%**: Add more tests or check uncovered lines

## Contributing

When adding new CI features:

1. Update `.github/workflows/ci.yml`
2. Add corresponding Makefile targets
3. Update this documentation
4. Test locally before pushing

For questions or issues, please refer to the main project documentation or open an issue.