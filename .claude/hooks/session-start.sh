#!/bin/bash
set -e

echo "🚀 Pattern Stack - Session Start Hook"
echo "======================================"

# Check if running in Claude Code remote environment
if [ -n "$CLAUDE_CODE_REMOTE" ]; then
    echo "📍 Running in Claude Code Web environment"
fi

# 1. Install uv if not available
if ! command -v uv &> /dev/null; then
    echo "⚠️  uv not found, installing..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
fi

echo "✓ uv version: $(uv --version)"

# 2. Start pre-installed PostgreSQL 16
echo ""
echo "🐘 Starting pre-installed PostgreSQL 16..."
if ! pg_isready &> /dev/null; then
    # Fix SSL key permissions
    chmod 600 /etc/ssl/private/ssl-cert-snakeoil.key 2>/dev/null || true
    service postgresql start
    sleep 2
fi

if pg_isready &> /dev/null; then
    echo "✓ PostgreSQL 16 running"

    # Create database and user for tests (using peer auth as postgres user)
    echo "  Creating pattern_stack database..."
    su - postgres -c "psql -c \"CREATE USER pattern_stack WITH PASSWORD 'password' CREATEDB;\"" 2>/dev/null || true
    su - postgres -c "psql -c \"CREATE DATABASE pattern_stack OWNER pattern_stack;\"" 2>/dev/null || true
    su - postgres -c "psql -c \"GRANT ALL PRIVILEGES ON DATABASE pattern_stack TO pattern_stack;\"" 2>/dev/null || true
    echo "✓ Database configured"
else
    echo "⚠️  PostgreSQL not available (tests will use SQLite)"
fi

# 3. Start pre-installed Redis 7.0
echo ""
echo "🔴 Starting pre-installed Redis 7.0..."
if ! redis-cli ping &> /dev/null; then
    redis-server --daemonize yes --port 6379
    sleep 1
fi

if redis-cli ping &> /dev/null; then
    echo "✓ Redis 7.0 running"
else
    echo "⚠️  Redis not available (tests will use memory cache)"
fi

# 4. Install Python dependencies
echo ""
echo "📦 Installing Python dependencies..."
uv sync --extra dev --extra test

# 5. Set up environment variables
if [ -n "$CLAUDE_ENV_FILE" ]; then
    echo ""
    echo "🔧 Configuring environment variables..."
    cat >> "$CLAUDE_ENV_FILE" << 'EOF'
# Pattern Stack - Using Pre-installed Services
export ENVIRONMENT=development
export DEBUG=true
export LOG_LEVEL=INFO
export TESTING_MODE=true

# Use pre-installed PostgreSQL 16 (not Docker)
export DATABASE_URL=postgresql+asyncpg://pattern_stack:password@localhost/pattern_stack
export TEST_DATABASE_URL=postgresql+asyncpg://pattern_stack:password@localhost/pattern_stack
export SYNC_TEST_DATABASE_URL=postgresql://pattern_stack:password@localhost/pattern_stack

# Use pre-installed Redis 7.0
export REDIS_ENABLED=true
export REDIS_URL=redis://localhost:6379/0
export CACHE_BACKEND=redis

# Event system
export EVENT_BACKEND=memory

# Test secrets
export SECRET_KEY=test-secret-key-for-development-only
export JWT_SECRET_KEY=test-jwt-secret-for-development-only
export CORS_ALLOW_ORIGINS=*

# Testing flags
export PYTEST_CURRENT_TEST=true
export CI=true
EOF
    echo "✓ Environment variables configured"
fi

# 6. Health check
echo ""
echo "🏥 Running health check..."
if uv run python -c "import pattern_stack; print('✓ Pattern Stack loaded')"; then
    echo "✓ Health check passed"
fi

echo ""
echo "✅ Session initialization complete!"
echo ""
echo "📊 Services Available:"
echo "   PostgreSQL 16 (pre-installed)"
echo "   Redis 7.0 (pre-installed)"
echo ""
echo "Available commands:"
echo "  make test-ci    - Run ALL tests in parallel (~2,000 tests) ⚡"
echo "  make test       - Run full test suite with coverage"
echo "  make test-fast  - Quick tests without slow tests"
echo "  make lint       - Code linting"
echo "  make typecheck  - Type checking"
echo ""
