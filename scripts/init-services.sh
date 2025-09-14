#!/bin/bash
# Initialize all services with databases and initial data

set -e

# Error handler function
error_handler() {
    local line_num=$1
    echo ""
    echo "❌ Error occurred in init-services.sh at line $line_num"
    echo "💡 Hint: Check service logs with 'docker-compose logs <service-name>'"
    exit 1
}

# Set up error trap
trap 'error_handler $LINENO' ERR

echo "🚀 Initializing Pattern Stack Services..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check if services are running
if ! docker-compose ps | grep -q "pattern-stack-postgres.*Up"; then
    echo "❌ Services are not running. Please run 'make services-up' first."
    exit 1
fi

# Wait for services to be healthy
echo "⏳ Waiting for services to be healthy..."
if ! ./scripts/wait-for-services.sh; then
    echo "❌ Services failed health checks. Check logs with 'docker-compose logs'"
    exit 1
fi

# Run Alembic migrations if available
if [ -f "alembic.ini" ]; then
    echo ""
    echo "📊 Running database migrations..."
    if uv run alembic upgrade head 2>/dev/null; then
        echo "✅ Migrations completed successfully"
    else
        echo "⚠️  No migrations to run or alembic not configured (this is okay for fresh installs)"
    fi
else
    echo "ℹ️  Alembic not configured, skipping migrations"
fi

# Initialize Redis data structures
echo ""
echo "🔑 Initializing Redis namespaces..."
if docker-compose exec -T redis redis-cli <<EOF
SELECT 0
SET pattern_stack:initialized "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
SET pattern_stack:cache:version "1.0"

SELECT 1
SET pattern_stack:sessions:initialized "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

SELECT 2
SET pattern_stack:ratelimit:initialized "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

SELECT 3
SET pattern_stack:features:initialized "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

SELECT 0
INFO keyspace
EOF
then
    echo "✅ Redis initialized with namespaces"
else
    echo "⚠️  Redis initialization had issues, but continuing..."
fi

# Check PostgreSQL initialization
echo ""
echo "🐘 Checking PostgreSQL initialization..."
if docker-compose exec -T postgres psql -U pattern_stack -d pattern_stack -c "
SELECT
    schemaname as schema,
    tablename as table,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables
WHERE schemaname IN ('app', 'audit', 'public')
ORDER BY schemaname, tablename;
" 2>/dev/null; then
    echo "✅ PostgreSQL schemas verified"
else
    echo "⚠️  PostgreSQL check had issues, but continuing..."
fi

# Check MinIO buckets (if MinIO init container ran)
echo ""
echo "📦 Checking MinIO buckets..."
if docker logs pattern-stack-minio-init 2>&1 | grep -q "MinIO initialization complete"; then
    echo "✅ MinIO buckets created"
else
    echo "⚠️  MinIO initialization pending or not configured"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Service initialization complete!"
echo ""
echo "📊 Database Schemas:"
echo "  - app.*     : Application tables"
echo "  - audit.*   : Audit/event tables"
echo "  - public.*  : Default/migration tables"
echo ""
echo "🔑 Redis Databases:"
echo "  - DB 0: Cache (default)"
echo "  - DB 1: Sessions"
echo "  - DB 2: Rate limiting"
echo "  - DB 3: Feature flags"
echo ""
echo "📦 MinIO Buckets:"
echo "  - pattern-stack : Main application storage"
echo "  - uploads       : User uploads"
echo "  - backups       : Backup storage"
echo "  - test-data     : Test/development data"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
