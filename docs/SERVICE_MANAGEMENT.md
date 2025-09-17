# Service Management Architecture

## Overview

The Pattern Stack service management system has been refactored into a reusable Python module that can be:
1. Used via Makefile commands (backwards compatible)
2. Imported as a Python library in downstream applications
3. Called via CLI commands after installation

## Architecture

### Module Structure

```
pattern_stack/atoms/services/
├── __init__.py         # Public API exports
├── manager.py          # ServiceManager - main interface
├── config.py           # Service configuration & profiles
├── docker_compose.py   # Docker Compose wrapper
└── ui_info.py         # UI URLs and credentials display
```

### CLI Structure

```
pattern_stack/organisms/cli/
├── main.py            # Main CLI entry point
├── services.py        # Services subcommand
└── validate.py        # Architecture validation
```

## Usage

### 1. Via Makefile (Recommended for Development)

```bash
# New Python-based commands
make services              # Show status
make services-start        # Start core services
make services-start-ui     # Start with UI tools
make services-stop         # Stop all services

# Legacy docker-compose commands (still available)
make services-up           # Traditional docker-compose up
make services-down         # Traditional docker-compose down
```

### 2. Via CLI (After Installation)

```bash
# After running: pip install pattern-stack
pattern-stack services up --profile core
pattern-stack services up --with-ui
pattern-stack services status
pattern-stack services down
pattern-stack services logs -f
```

### 3. As Python Library

```python
from pattern_stack.atoms.services import ServiceManager
from pattern_stack.atoms.services.config import ServiceProfile, RedisUI

# Create manager
manager = ServiceManager(
    project_prefix="myapp",
    env_file=".env"
)

# Start services
manager.start(
    profile=ServiceProfile.UI_NATIVE,
    redis_ui=RedisUI.INSIGHT
)

# Check status
manager.status()

# Stop services
manager.stop()
```

## Service Profiles

- **core**: PostgreSQL, Redis, MinIO (no UI)
- **ui**: Core + Adminer + Redis Commander
- **ui-native**: Core + Adminer + RedisInsight (ARM64 native)
- **full**: All available services
- **redis-commander**: Core + Redis Commander specifically
- **redis-insight**: Core + RedisInsight specifically

## Benefits for Downstream Apps

1. **Programmatic Control**: Full Python API for service management
2. **Consistent Interface**: Same commands work everywhere
3. **Configuration Management**: Environment-aware with .env support
4. **Container Naming**: Project-specific prefixes prevent conflicts
5. **Health Checks**: Built-in service health monitoring
6. **UI Information**: Automatic display of URLs and credentials

## Environment Variables

```bash
# In .env file
PROJECT_PREFIX=myapp  # Container names: myapp-pattern-stack-postgres
REDIS_INSIGHT_PORT=8001
REDIS_COMMANDER_PORT=8081
```

## Migration Path

The system maintains full backwards compatibility while offering new capabilities:

1. **Phase 1** (Current): New commands available alongside legacy
2. **Phase 2**: Deprecate legacy commands in documentation
3. **Phase 3**: Full migration to Python-based management

## Example: Downstream Integration

```python
# In your project's setup.py or management script
from pattern_stack.atoms.services import ServiceManager

def setup_dev_environment():
    """Set up development environment for your app."""
    manager = ServiceManager(project_prefix="myapp")

    # Start services
    print("Starting development services...")
    manager.start(profile=ServiceProfile.UI_NATIVE)

    # Run migrations
    print("Running database migrations...")
    subprocess.run(["alembic", "upgrade", "head"])

    # Initialize data
    print("Loading seed data...")
    load_seed_data()

    print("Development environment ready!")
    manager.show_urls()
```

This architecture enables Pattern Stack services to be easily integrated into any downstream application while maintaining the simplicity of Makefile commands for local development.