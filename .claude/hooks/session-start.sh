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

# 2. Install Python dependencies
echo ""
echo "📦 Installing Python dependencies..."
uv sync --extra dev --extra test

# 3. Set up environment variables
if [ -n "$CLAUDE_ENV_FILE" ]; then
    echo ""
    echo "🔧 Configuring environment variables..."
    cat >> "$CLAUDE_ENV_FILE" << 'EOF'
# Pattern Stack - In-Memory Testing Environment
export ENVIRONMENT=development
export DEBUG=true
export LOG_LEVEL=INFO
export TESTING_MODE=true

# Use SQLite in-memory (Docker services unavailable)
export DATABASE_URL=sqlite+aiosqlite:///:memory:
export TEST_DATABASE_URL=sqlite+aiosqlite:///:memory:
export SYNC_TEST_DATABASE_URL=sqlite:///:memory:

# Use memory backends
export REDIS_ENABLED=false
export CACHE_BACKEND=memory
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

# 4. Health check
echo ""
echo "🏥 Running health check..."
if uv run python -c "import pattern_stack; print('✓ Pattern Stack loaded')"; then
    echo "✓ Health check passed"
fi

echo ""
echo "✅ Session initialization complete!"
echo ""
echo "📊 Test Coverage:"
echo "   ~1,700 tests work with SQLite/memory (~85%)"
echo "   ~156 tests require PostgreSQL (skipped)"
echo ""
echo "Available commands:"
echo "  make test-ci    - Run tests in parallel (CI mode, ~1,700 tests) ⚡"
echo "  make test-fast  - Quick tests without slow tests"
echo "  make test-unit  - Unit tests only (~216 tests)"
echo "  make lint       - Code linting"
echo "  make typecheck  - Type checking"
echo ""
