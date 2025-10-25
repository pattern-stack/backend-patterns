# Finance Tracker Infrastructure Guide

## Overview

The finance tracker is a **self-contained example** showing how to build applications with Pattern Stack. It demonstrates infrastructure management best practices while leveraging Pattern Stack's built-in services.

## Architecture Decision

**Approach:** Self-contained Makefile that uses Pattern Stack's infrastructure
- ✅ Works from the `examples/finance_tracker/` directory
- ✅ Shows how real applications would be structured
- ✅ Leverages Pattern Stack's Docker Compose setup
- ✅ No duplication of infrastructure code
- ✅ Easy for developers to understand and copy

## Infrastructure Components

### Provided by Pattern Stack

The finance tracker uses Pattern Stack's Docker Compose infrastructure (from repository root):

```yaml
# docker-compose.yml (in repo root)
services:
  postgres:    # Port 5432
  redis:       # Port 6379
  minio:       # Ports 9000/9001
  adminer:     # Port 8080 (optional)
  redis-commander: # Port 8081 (optional)
```

### Finance Tracker Specific

- **Database:** `finance_tracker_demo` (created automatically by demo_rich.py)
- **Settings:** `config/settings.py` with environment variable support
- **Makefile:** Self-contained command interface (see below)

## Command Structure

### From Finance Tracker Directory

All commands work from `examples/finance_tracker/`:

```bash
# Setup
make install       # Install Pattern Stack + dependencies
make db-up         # Start PostgreSQL (uses ../..  infrastructure)

# Development
make demo-seed     # Run demo with data
make api           # Start FastAPI server
make test          # Run tests

# Database
make db-shell      # PostgreSQL shell
make db-reset      # Reset database
```

### From Repository Root (Alternative)

You can also use Pattern Stack's commands directly:

```bash
# Infrastructure
make services-up           # Start all services
make services-down         # Stop all services
make services-status       # Check status

# Application
python examples/finance_tracker/demo_rich.py --seed
```

## Development vs Deployment

### Development (Local)

**Option 1: Self-contained (recommended for this example)**
```bash
cd examples/finance_tracker
make db-up
make demo-seed
make api
```

**Option 2: Full Pattern Stack infrastructure**
```bash
cd /path/to/repo/root
make services-up-with-ui   # Includes web UIs
make services-init          # Initialize all services
python examples/finance_tracker/demo_rich.py --seed
```

### Deployment (Production)

For production, you would typically:

1. **Use managed services:**
   - AWS RDS (PostgreSQL)
   - AWS ElastiCache (Redis)
   - AWS S3 (instead of MinIO)

2. **Container orchestration:**
   - Kubernetes (EKS, GKE, AKS)
   - AWS ECS/Fargate
   - Google Cloud Run
   - Railway, Render, Fly.io

3. **Environment configuration:**
   ```bash
   # .env.production
   FINANCE_TRACKER_DATABASE_URL=postgresql+asyncpg://...@prod-db:5432/finance_tracker
   FINANCE_TRACKER_REDIS_URL=redis://...@prod-redis:6379/0
   FINANCE_TRACKER_ENVIRONMENT=production
   FINANCE_TRACKER_DEBUG=false
   ```

4. **Infrastructure as Code:**
   - Terraform
   - AWS CloudFormation
   - Pulumi
   - Helm charts (for Kubernetes)

## Database Setup

### Automatic (Recommended)

The demo script creates the database automatically:

```bash
make demo-seed  # Creates finance_tracker_demo + schema + data
```

### Manual

```bash
# Start PostgreSQL
make db-up

# Create database manually
make db-shell
CREATE DATABASE finance_tracker_demo WITH OWNER pattern_stack;

# Run demo to create schema
make demo
```

## Environment Variables

The finance tracker supports environment variables with the `FINANCE_TRACKER_` prefix:

```bash
# Copy example
cp .env.example .env

# Key variables:
FINANCE_TRACKER_DATABASE_URL    # Database connection
FINANCE_TRACKER_REDIS_URL       # Redis connection (optional)
FINANCE_TRACKER_DEBUG           # Enable debug mode
FINANCE_TRACKER_LOG_LEVEL       # Logging level
```

See [.env.example](.env.example) for full configuration options.

## Makefile Design

The [Makefile](Makefile) demonstrates best practices:

1. **Self-contained:** Works from the finance_tracker directory
2. **Delegates infrastructure:** Uses `cd ../.. && make ...` for shared services
3. **Smart detection:** Checks if services are running before starting
4. **Clear output:** Helpful messages and formatted help
5. **Safety features:** Confirmation prompts for destructive operations

### Key Patterns

**Starting services (idempotent):**
```makefile
db-up:
    @if ! docker ps | grep -q pattern-stack-postgres; then \
        cd ../.. && make db-up; \
    else \
        echo "✅ PostgreSQL already running"; \
    fi
```

**Running tests (correct path):**
```makefile
test:
    cd ../.. && $(PYTHON) pytest examples/finance_tracker/__tests__/ -v
```

## For Other Projects

To use this approach in your own Pattern Stack applications:

1. **Copy the Makefile** to your project
2. **Adjust paths** (`ROOT_DIR` or `cd` commands)
3. **Customize commands** for your specific needs
4. **Keep infrastructure simple** - delegate to Pattern Stack when possible

## Troubleshooting

See [README.md#troubleshooting](README.md#troubleshooting) for common issues and solutions.
