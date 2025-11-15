#!/bin/bash
set -e

echo "🚀 Pattern Stack - Session Start Hook"
echo "======================================"

# Only run in Claude Code remote environment
if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  echo "Skipping session-start hook (not in remote environment)"
  exit 0
fi

echo "📍 Running in Claude Code Web environment"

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

# 3. Ensure Docker is available for testcontainers
echo ""
echo "🐳 Checking Docker availability..."

# Install Docker if not present
if ! command -v docker &> /dev/null; then
    echo "  Installing Docker static binaries..."
    curl -fsSL https://download.docker.com/linux/static/stable/x86_64/docker-24.0.7.tgz -o /tmp/docker.tgz
    cd /tmp && tar xzf docker.tgz && cp docker/* /usr/local/bin/
    cd - > /dev/null
    echo "  ✓ Docker binaries installed"
fi

# Start Docker daemon if not running
if ! docker info &> /dev/null; then
    echo "  Starting Docker daemon..."
    # Install required dependencies
    apt-get update -qq > /dev/null 2>&1
    apt-get install -y -qq iptables fuse-overlayfs kmod > /dev/null 2>&1

    # Start dockerd in background
    dockerd --storage-driver=vfs --iptables=false > /tmp/dockerd.log 2>&1 &

    # Wait for Docker to be ready
    for i in {1..30}; do
        if docker info &> /dev/null 2>&1; then
            echo "  ✓ Docker daemon ready"
            break
        fi
        sleep 1
        if [ $i -eq 30 ]; then
            echo "  ⚠️  Docker daemon failed to start (check /tmp/dockerd.log)"
            echo "  Tests will attempt to run but may fail"
        fi
    done
else
    echo "✓ Docker daemon already running"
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
echo "🧪 Environment ready:"
echo "   - Python dependencies installed"
echo "   - Docker available for testcontainers"
echo ""
echo "Available commands:"
echo "  make test-ci    - Run tests in parallel (~2,000 tests) ⚡"
echo "  make test       - Run full test suite with coverage"
echo "  make lint       - Code linting"
echo "  make typecheck  - Type checking"
echo ""
echo "⚠️  NOTE: Requires 'Full' internet access to pull Docker images"
echo "   Update environment network setting if needed"
echo ""
