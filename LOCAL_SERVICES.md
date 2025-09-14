# Local Development Services

This document describes the local development services setup for Pattern Stack.

## Quick Start

```bash
# Start all services
make services-up

# Check services health
make services-check

# View service logs
make services-logs

# Stop services
make services-down
```

## Services

### PostgreSQL 15
- **URL**: `postgresql://pattern_stack:password@localhost:5432/pattern_stack`
- **Port**: 5432
- **Credentials**: pattern_stack/password
- **Data**: Persisted in Docker volume

### Redis 7
- **URL**: `redis://localhost:6379`
- **Port**: 6379
- **Data**: Persisted in Docker volume (AOF enabled)
- **Usage**: Cache backend, future pub/sub

### MinIO (S3-compatible)
- **API URL**: `http://localhost:9000`
- **Console URL**: `http://localhost:9001`
- **Credentials**: minioadmin/minioadmin
- **Default Bucket**: pattern-stack
- **Data**: Persisted in Docker volume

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
# Start services and wait for health
make services-up
make services-wait

# Check service health
make services-check        # Python-based health check
make services-status       # Docker status

# Access service CLIs
make db-shell             # PostgreSQL shell
make redis-cli            # Redis CLI
make minio-console        # Open MinIO web console

# Clean up (WARNING: Deletes all data)
make services-clean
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
