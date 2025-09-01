# Docker-Containerized CI Environment

This directory contains a complete Docker-based CI/CD environment for Pattern Stack that provides isolated test execution with proper runner assignments and database separation.

## 🏗️ Architecture Overview

### Test Environment Isolation
- **Unit Tests**: Fast, parallel execution (no database dependencies)
- **Integration Tests**: PostgreSQL-dependent tests with shared database
- **Benchmark Tests**: Isolated performance testing with dedicated database
- **Code Quality**: Linting, formatting, and type checking
- **Architecture**: Dependency validation and architecture rules

### Runner Assignment Strategy
- **github-runner-1**: Unit tests, Architecture validation (load balanced)
- **github-runner-2**: Integration tests with PostgreSQL
- **github-runner-3**: **DEDICATED** benchmark runner (isolation critical)
- **github-runner-4**: Code quality, Type checking, Multi-Python testing

### Database Separation
```yaml
postgres-integration:   # Shared database for integration tests
  environment:
    POSTGRES_DB: integration_db

postgres-benchmark:     # Isolated database for benchmarks
  environment:
    POSTGRES_DB: benchmark_db
  command: >              # Performance-tuned PostgreSQL
    postgres -c shared_buffers=256MB -c effective_cache_size=1GB
```

## 🚀 Quick Start

### Local Testing (Recommended First Step)

```bash
# Test individual components
./scripts/test-ci-local.sh unit            # Fast unit tests
./scripts/test-ci-local.sh integration     # Database tests
./scripts/test-ci-local.sh quality         # Code quality checks

# Test everything (except benchmarks)
./scripts/test-ci-local.sh all

# Include benchmarks (takes time)
./scripts/test-ci-local.sh --with-benchmarks

# Quick development check
./scripts/test-ci-local.sh dev
```

### Runner Simulation

```bash
# Simulate specific GitHub runners
./scripts/runner-simulation.sh simulate github-runner-1
./scripts/runner-simulation.sh simulate github-runner-3 benchmark

# Simulate full CI pipeline
./scripts/runner-simulation.sh full-ci

# Show runner configuration
./scripts/runner-simulation.sh info
```

### Manual Docker Compose Usage

```bash
# Individual profiles
docker-compose -f docker-compose.ci.yml --profile unit up --abort-on-container-exit
docker-compose -f docker-compose.ci.yml --profile integration up --abort-on-container-exit
docker-compose -f docker-compose.ci.yml --profile benchmark up --abort-on-container-exit

# Multiple profiles
docker-compose -f docker-compose.ci.yml --profile unit --profile quality up --abort-on-container-exit

# All tests
docker-compose -f docker-compose.ci.yml --profile all up --abort-on-container-exit
```

## 📋 Available Test Profiles

| Profile | Purpose | Database | Parallelization | Typical Runner |
|---------|---------|----------|----------------|----------------|
| `unit` | Fast unit tests | None | Yes (auto) | github-runner-1 |
| `integration` | Database integration | postgres-integration | Limited | github-runner-2 |
| `benchmark` | Performance tests | postgres-benchmark | **NO** (Sequential) | github-runner-3 |
| `quality` | Linting, formatting | None | Yes | github-runner-4 |
| `architecture` | Architecture validation | None | Yes | github-runner-1 |
| `dev` | Quick development check | None | Yes | Any |
| `fast` | Unit + Quality (quick feedback) | None | Yes | Any |
| `all` | Everything | Both databases | Mixed | All runners |

## 🔧 Configuration Files

### Core Files
- **`docker-compose.ci.yml`**: Multi-profile test environment definition
- **`Dockerfile.ci`**: Optimized container for test execution
- **`.github/workflows/ci.yml`**: GitHub Actions workflow with runner assignments

### Testing Scripts
- **`scripts/test-ci-local.sh`**: Local testing and validation
- **`scripts/runner-simulation.sh`**: GitHub runner simulation

## 🎯 Test Execution Flow

### GitHub Actions Workflow
1. **Unit Tests** (github-runner-1) - Fast feedback
2. **Integration Tests** (github-runner-2) - Database validation
3. **Code Quality** (github-runner-4) - Linting and formatting
4. **Type Check** (github-runner-4) - MyPy validation
5. **Architecture** (github-runner-1) - Dependency rules
6. **Benchmarks** (github-runner-3) - Performance validation (PR only)

### Local Development Workflow
1. **Development Check**: `./scripts/test-ci-local.sh dev`
2. **Full Validation**: `./scripts/test-ci-local.sh all`
3. **Pre-commit**: `./scripts/test-ci-local.sh unit quality`

## 🚨 Important Notes

### Benchmark Test Isolation
Benchmark tests **MUST** run in isolation for accurate results:
- Use dedicated `github-runner-3` only
- Sequential execution (no parallelization)
- Dedicated database (`postgres-benchmark`)
- No other containers/processes during benchmark runs

### Database Connection URLs
Tests automatically use the correct database:
```bash
# Integration tests
DATABASE_URL=postgresql+asyncpg://test_user:test_pass@postgres-integration:5432/integration_db

# Benchmark tests
DATABASE_URL=postgresql+asyncpg://bench_user:bench_pass@postgres-benchmark:5432/benchmark_db
```

### Resource Requirements
- **Minimum**: 4 CPU cores, 8GB RAM
- **Recommended**: 8 CPU cores, 16GB RAM
- **Benchmark runner**: Dedicated resources (no other processes)

## 🐛 Troubleshooting

### Common Issues

**Docker permission errors:**
```bash
sudo chmod 666 /var/run/docker.sock
```

**Container build failures:**
```bash
docker system prune -a  # Clean up Docker cache
./scripts/test-ci-local.sh cleanup
```

**Test result extraction:**
```bash
# Results are stored in containers at /tmp/results/
docker-compose -f docker-compose.ci.yml cp unit-tests:/tmp/results/. ./test-results/
```

**Database connection timeouts:**
- Check if PostgreSQL containers are healthy
- Wait for health checks to pass
- Increase timeout values if needed

### Debug Commands

```bash
# View container logs
docker-compose -f docker-compose.ci.yml logs unit-tests

# Interactive container access
docker-compose -f docker-compose.ci.yml run --rm unit-tests bash

# Health check verification
docker-compose -f docker-compose.ci.yml ps
docker-compose -f docker-compose.ci.yml exec postgres-integration pg_isready
```

## 🔄 Migration from Legacy CI

### Before (Legacy CI Issues)
- Self-hosted runners with Docker permission problems
- Mixed test execution causing benchmark contamination
- PostgreSQL testcontainers with 120s timeout failures
- No runner-specific workload distribution

### After (Docker-Containerized CI)
- ✅ Isolated test environments with dedicated databases
- ✅ Proper benchmark isolation on dedicated runner
- ✅ Reliable PostgreSQL startup with health checks
- ✅ Efficient runner utilization across 4 runners
- ✅ Local testing capability for development

## 📈 Performance Benefits

- **Faster Feedback**: Unit tests complete in ~2-3 minutes
- **Parallel Execution**: Multiple test types run simultaneously
- **Resource Efficiency**: Each runner handles appropriate workload
- **Reliable Benchmarks**: Isolated environment prevents contamination
- **Developer Productivity**: Local testing matches CI exactly

## 🎛️ Customization

### Adding New Test Types
1. Add service to `docker-compose.ci.yml`
2. Create new profile
3. Update GitHub Actions workflow
4. Add to testing scripts

### Modifying Runner Assignments
Update the `runs-on` field in `.github/workflows/ci.yml`:
```yaml
new-test-type:
  runs-on: github-runner-X  # Choose appropriate runner
```

### Database Configuration
Modify PostgreSQL settings in `docker-compose.ci.yml`:
```yaml
postgres-integration:
  command: >
    postgres
    -c max_connections=200
    -c shared_buffers=512MB
```

---

**Ready to test?** Start with: `./scripts/test-ci-local.sh dev`
