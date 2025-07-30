# Branch Protection Rules for Pattern Stack

This document describes the recommended branch protection rules for the Pattern Stack repository to ensure code quality and maintain architectural integrity.

## Main Branch Protection

The `main` branch should be protected with the following rules:

### Required Status Checks

Before merging any pull request to `main`, the following CI checks must pass:

1. **Test Suite** (`test`)
   - Runs all unit, integration, and performance tests
   - Must achieve minimum 80% code coverage
   - Tests run on Python 3.11 and 3.12

2. **Linting** (`lint`)
   - Enforces code style with Ruff
   - Checks code formatting
   - No linting errors allowed

3. **Type Checking** (`type-check`)
   - Runs mypy in strict mode
   - All code must be properly typed
   - No type errors allowed

4. **Architecture Validation** (`architecture-check`)
   - Validates Atomic Architecture boundaries
   - Ensures proper layer dependencies
   - No architecture violations allowed

### Merge Requirements

- **Require pull request reviews**: At least 1 approval required
- **Dismiss stale pull request approvals**: When new commits are pushed
- **Require review from CODEOWNERS**: If configured
- **Require branches to be up to date**: Before merging
- **Require conversation resolution**: Before merging
- **Require signed commits**: Optional but recommended

### Additional Protection

- **Restrict who can push to matching branches**: Only maintainers
- **Allow force pushes**: Disabled
- **Allow deletions**: Disabled
- **Lock branch**: Disabled (to allow merges)

## GitHub Settings Configuration

To configure these rules in GitHub:

1. Navigate to **Settings** → **Branches**
2. Click **Add rule** or edit existing rule for `main`
3. Configure the following:

```yaml
Branch name pattern: main

Protect matching branches:
  ✅ Require a pull request before merging
     ✅ Require approvals: 1
     ✅ Dismiss stale pull request approvals when new commits are pushed
     ✅ Require review from CODEOWNERS
  
  ✅ Require status checks to pass before merging
     ✅ Require branches to be up to date before merging
     Status checks:
       - CI / Test Python 3.11
       - CI / Test Python 3.12
       - CI / Lint and Format
       - CI / Type Check
       - CI / Architecture Validation
  
  ✅ Require conversation resolution before merging
  
  ✅ Require signed commits (optional)
  
  ✅ Include administrators
  
  ✅ Restrict who can push to matching branches
     - Add teams/users who can merge
```

## Feature Branch Guidelines

For feature branches (`feature/*`):

- No direct commits to `main` (enforced by pre-commit hook)
- All features must be developed in feature branches
- Branch naming convention: `feature/pts-{ticket-number}-{description}`
- Delete branches after merge

## CI/CD Pipeline Features

The CI/CD pipeline includes:

### Continuous Integration
- Multi-version Python testing (3.11, 3.12)
- Code coverage reporting with 80% minimum threshold
- Automated linting and formatting checks
- Type checking with mypy strict mode
- Architecture boundary validation
- Performance benchmarking on PRs

### Pre-commit Hooks
- Code formatting with Ruff
- Type checking
- Architecture validation (on push)
- Prevent direct commits to main
- Various file and security checks

### Performance Monitoring
- Benchmarks run on all PRs
- Comparison against main branch baseline
- Results posted to PR summary
- Performance regression detection

## Local Development Setup

To ensure your local environment matches CI:

```bash
# Install pre-commit hooks
uv run pre-commit install
uv run pre-commit install --hook-type pre-push

# Run all checks locally
make lint        # Run linting
make type-check  # Run type checking
make test        # Run tests with coverage
make validate    # Run architecture validation

# Or run all checks at once
make ci
```

## Troubleshooting

### Common Issues

1. **Architecture Violations**
   ```bash
   # Run architecture check locally
   uv run python -m pattern_stack.cli.validate --verbose
   ```

2. **Type Checking Failures**
   ```bash
   # Run mypy locally
   uv run mypy pattern_stack app
   ```

3. **Coverage Below Threshold**
   ```bash
   # Run tests with coverage report
   uv run pytest --cov=app --cov-report=term-missing
   ```

### Emergency Procedures

If you need to bypass protection temporarily:

1. Only repository administrators can bypass
2. Document the reason in the PR
3. Create a follow-up issue to address the bypass
4. Re-enable all protections immediately after

## Monitoring and Compliance

- Review CI/CD metrics weekly
- Monitor test coverage trends
- Track architecture violation patterns
- Adjust rules based on team feedback

Remember: These rules exist to maintain code quality and architectural integrity. They should enable, not hinder, development velocity.