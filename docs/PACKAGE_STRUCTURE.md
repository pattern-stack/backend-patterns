# Pattern Stack Package Structure

## Directory Organization

Pattern Stack uses a clear separation between application code and package tooling:

```
pattern_stack/
├── __cli__/          # Package CLI tools (services, init, etc.)
├── __docker__/       # Docker files packaged with distribution
├── __tests__/        # Test suite
├── atoms/            # Atomic Architecture: Foundation layer
├── features/         # Atomic Architecture: Data services
├── molecules/        # Atomic Architecture: Business logic
├── organisms/        # Atomic Architecture: User interfaces
│   └── cli/         # Application CLI (business logic)
├── core/            # Framework core (loader, registry, validator)
└── testing/         # Testing utilities
```

## Key Design Decisions

### Special Directories (__ prefix)
These directories contain package infrastructure, not application code:

- **`__cli__/`** - Package management commands (`pattern-stack` CLI)
- **`__docker__/`** - Docker Compose and related files
- **`__tests__/`** - Test suite

The double underscore prefix:
1. Groups infrastructure at the top of directory listings
2. Clearly separates from application code
3. Follows Python conventions for special directories

### Application vs Package CLI

**Package CLI** (`__cli__/`)
- Service management (`pattern-stack services up`)
- Project initialization (`pattern-stack init`)
- Development tools
- Ships with the package for all users

**Application CLI** (`organisms/cli/`)
- Business logic commands
- Architecture validation
- App-specific functionality
- Your application's CLI interface

### Docker Compose Distribution

Docker files are packaged and distributed with Pattern Stack:

1. **Packaged Files** - Live in `__docker__/` and ship with pip install
2. **Override Pattern** - Users create `docker-compose.override.yml` locally
3. **Auto-discovery** - CLI finds and uses both base and override files

### Usage Flow

```bash
# Install Pattern Stack
pip install pattern-stack

# Initialize a new project
pattern-stack init my-project
cd my-project

# Start services (uses packaged docker-compose.yml)
pattern-stack services up

# Add custom services via override
edit docker-compose.override.yml

# Services now include both base and custom
pattern-stack services up
```

## Future Improvements

The current structure sets us up for a cleaner package layout:

```
pattern_stack/
├── src/              # Application source code
│   ├── atoms/
│   ├── features/
│   ├── molecules/
│   └── organisms/
├── package/          # Package-only files
│   ├── cli/
│   ├── docker/
│   └── templates/
└── tests/
```

But the current `__prefix__` approach works well and requires minimal changes.