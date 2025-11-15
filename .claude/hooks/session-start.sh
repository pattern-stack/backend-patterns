#!/bin/bash
set -e

echo "🚀 Pattern Stack - Session Start Hook"
echo "======================================"

# Check if running in Claude Code remote environment
if [ -n "$CLAUDE_CODE_REMOTE" ]; then
    echo "📍 Running in Claude Code Web environment"
fi

# 1. Install uv if not available (Claude Code web should have it)
if ! command -v uv &> /dev/null; then
    echo "⚠️  uv not found, installing..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
fi

echo "✓ uv version: $(uv --version)"

# 2. Install Python dependencies
echo ""
echo "📦 Installing Python dependencies..."
uv sync --extra dev --extra test

# 3. Set up environment variables for Claude Code
if [ -n "$CLAUDE_ENV_FILE" ]; then
    echo ""
    echo "🔧 Configuring environment variables..."

    # Export critical environment variables for subsequent bash commands
    cat >> "$CLAUDE_ENV_FILE" << 'EOF'
# Pattern Stack Environment
export ENVIRONMENT=development
export DEBUG=true
export LOG_LEVEL=INFO
export TESTING_MODE=true

# Database - Use in-memory SQLite for tests (no Docker needed)
export DATABASE_URL=sqlite+aiosqlite:///:memory:
export TEST_DATABASE_URL=sqlite+aiosqlite:///:memory:
export SYNC_TEST_DATABASE_URL=sqlite:///:memory:

# Disable services that require Docker
export REDIS_ENABLED=false
export CACHE_BACKEND=memory

# Event system - use memory backend
export EVENT_BACKEND=memory

# Security (use weak settings for testing)
export SECRET_KEY=test-secret-key-for-development-only
export JWT_SECRET_KEY=test-jwt-secret-for-development-only

# CORS (allow all for development)
export CORS_ALLOW_ORIGINS=*

# Testing flags
export PYTEST_CURRENT_TEST=true
export CI=true
EOF

    echo "✓ Environment variables configured"
fi

# 4. Verify PostgreSQL is NOT available (expected in Claude Code web)
if command -v psql &> /dev/null; then
    echo "ℹ️  PostgreSQL client available (but Docker not accessible)"
else
    echo "ℹ️  PostgreSQL not available (expected - using SQLite for tests)"
fi

# 5. Verify Redis is NOT available (expected in Claude Code web)
if command -v redis-cli &> /dev/null; then
    echo "ℹ️  Redis client available (but Docker not accessible)"
else
    echo "ℹ️  Redis not available (expected - using memory cache)"
fi

# 6. Run a quick health check
echo ""
echo "🏥 Running health check..."
if uv run python -c "import pattern_stack; print(f'✓ Pattern Stack loaded successfully')"; then
    echo "✓ Health check passed"
else
    echo "⚠️  Health check failed - but continuing..."
fi

echo ""
echo "✅ Session initialization complete!"
echo ""
echo "Available commands:"
echo "  make test-fast     - Run quick tests (no slow tests, ~1,700 tests)"
echo "  make test-unit     - Run unit tests only (~216 tests)"
echo "  make lint          - Run code linting"
echo "  make format        - Format code"
echo "  make typecheck     - Run type checking"
echo "  make validate      - Run architecture validation"
echo ""
echo "⚠️  NOTE: Docker services not available in Claude Code Web."
echo "   ~85% of tests work with SQLite/memory backends (~1,700/2,000 tests)"
echo "   ~15% of tests require PostgreSQL and will be skipped (~156 tests)"
echo ""
echo "💡 For full test suite with Docker, use local development environment"
echo ""
