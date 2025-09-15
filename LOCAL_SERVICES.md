# Local Development Services

This document describes the local development services setup for Pattern Stack.

## Quick Start

```bash
# Start core services only (no UIs)
make services-up

# Start services WITH web UIs (recommended for development)
make services-up-with-ui

# Check services health
make services-check

# View all UI URLs
make services-ui-urls

# Stop services
make services-down
```

## Core Services

### PostgreSQL 15
- **URL**: `postgresql://pattern_stack:password@localhost:5432/pattern_stack`
- **Port**: 5432
- **Credentials**: pattern_stack/password
- **Data**: Persisted in Docker volume
- **Web UI**: Adminer at http://localhost:8080 (when using `services-up-with-ui`)

### Redis 7
- **URL**: `redis://localhost:6379`
- **Port**: 6379
- **Data**: Persisted in Docker volume (AOF enabled)
- **Usage**: Cache backend, future pub/sub
- **Web UI**: Redis Commander at http://localhost:8081 (when using `services-up-with-ui`)

### MinIO (S3-compatible)
- **API URL**: `http://localhost:9000`
- **Console URL**: `http://localhost:9001` (always available)
- **Credentials**: minioadmin/minioadmin
- **Default Bucket**: pattern-stack
- **Data**: Persisted in Docker volume

## Web UIs

When starting services with `make services-up-with-ui`, you get:

### Adminer (PostgreSQL)
- **URL**: http://localhost:8080
- **Features**: Browse tables, run queries, import/export data
- **Login**:
  - Server: `postgres`
  - Username: `pattern_stack`
  - Password: `password`
  - Database: `pattern_stack`

### Redis Commander
- **URL**: http://localhost:8081
- **Features**: Browse keys, view/edit values, monitor activity
- **No login required** (unless configured in .env)

### MinIO Console
- **URL**: http://localhost:9001
- **Features**: Manage buckets, upload files, set policies
- **Login**: minioadmin/minioadmin

## Configuration

### For Development

Copy the local environment template:
```bash
cp .env.local .env
```

This preconfigures all service URLs and credentials for local development.

### Environment Variables

The services use these environment variables from `.env`:
- `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_PORT` - PostgreSQL
- `REDIS_PORT` - Redis
- `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, `MINIO_PORT`, `MINIO_CONSOLE_PORT` - MinIO

## Service Management

```bash
# Start services
make services-up          # Core services only
make services-up-with-ui  # Include web UIs

# Check service health
make services-check        # Python-based health check
make services-status       # Docker status
make services-wait        # Wait for services to be ready

# Access services
make db-shell             # PostgreSQL CLI
make redis-cli            # Redis CLI
make adminer              # Open Adminer (PostgreSQL UI)
make minio-console        # Open MinIO console
make services-ui-urls     # Show all UI URLs

# Maintenance
make services-logs        # View logs
make services-restart     # Restart all services
make services-clean       # Stop and DELETE all data
```

## Testing

Run the comprehensive service test:
```bash
uv run python scripts/test_services.py
```

## CI/Testing Strategy

- **Unit Tests**: Use testcontainers (fast, isolated)
- **Integration Tests**: Use Docker Compose services
- **Development**: Use Docker Compose services
- **CI**: Can use either testcontainers or Docker Compose

## Troubleshooting

If services fail to start:
1. Check ports aren't already in use: `lsof -i :5432` (PostgreSQL), `lsof -i :6379` (Redis), `lsof -i :9000` (MinIO)
2. Check Docker is running: `docker ps`
3. Check logs: `make services-logs`
4. Clean and restart: `make services-clean && make services-up`
