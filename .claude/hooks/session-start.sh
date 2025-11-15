#!/bin/bash
# SessionStart hook for Pattern Stack - Sets up Docker services and dependencies
set -euo pipefail

# Only run in Claude Code remote environment
if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  echo "Skipping session-start hook (not in remote environment)"
  exit 0
fi

echo "🚀 Pattern Stack SessionStart Hook"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Step 1: Install Docker if not already installed
if ! command -v docker &> /dev/null; then
    echo "📦 Installing Docker..."

    # Update package lists
    apt-get update -qq

    # Install prerequisites
    apt-get install -y -qq \
        ca-certificates \
        curl \
        gnupg \
        lsb-release

    # Add Docker's official GPG key
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    chmod a+r /etc/apt/keyrings/docker.gpg

    # Set up Docker repository
    echo \
      "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
      $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

    # Install Docker Engine
    apt-get update -qq
    apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

    echo "✅ Docker installed successfully"
else
    echo "✅ Docker already installed ($(docker --version))"
fi

# Step 2: Start Docker daemon if not running
if ! docker info &> /dev/null; then
    echo "🐳 Starting Docker daemon..."
    dockerd > /tmp/dockerd.log 2>&1 &

    # Wait for Docker to be ready (max 30 seconds)
    echo "⏳ Waiting for Docker to be ready..."
    for i in {1..30}; do
        if docker info &> /dev/null; then
            echo "✅ Docker daemon is ready"
            break
        fi
        sleep 1
        if [ $i -eq 30 ]; then
            echo "❌ Docker daemon failed to start. Check /tmp/dockerd.log for details"
            exit 1
        fi
    done
else
    echo "✅ Docker daemon already running"
fi

# Step 3: Install Python dependencies
echo ""
echo "🐍 Installing Python dependencies with uv..."
if uv sync --extra dev --extra test; then
    echo "✅ Python dependencies installed"
else
    echo "❌ Failed to install Python dependencies"
    exit 1
fi

# Step 4: Start Docker Compose services
echo ""
echo "🐳 Starting Docker Compose services (PostgreSQL, Redis, MinIO)..."
cd "${CLAUDE_PROJECT_DIR}"

if docker-compose up -d; then
    echo "✅ Services started successfully"
else
    echo "❌ Failed to start services"
    exit 1
fi

# Step 5: Wait for services to be healthy
echo ""
echo "⏳ Waiting for services to be healthy..."
sleep 5

# Check PostgreSQL
echo -n "  Checking PostgreSQL... "
for i in {1..30}; do
    if docker-compose exec -T postgres pg_isready -U pattern_stack &> /dev/null; then
        echo "✅"
        break
    fi
    sleep 1
    if [ $i -eq 30 ]; then
        echo "❌ (timeout)"
    fi
done

# Check Redis
echo -n "  Checking Redis... "
for i in {1..30}; do
    if docker-compose exec -T redis redis-cli ping &> /dev/null; then
        echo "✅"
        break
    fi
    sleep 1
    if [ $i -eq 30 ]; then
        echo "❌ (timeout)"
    fi
done

# Step 6: Initialize services (migrations, Redis namespaces, etc.)
echo ""
echo "🔧 Initializing services..."

# Run migrations if alembic is configured
if [ -f "alembic.ini" ]; then
    echo -n "  Running database migrations... "
    if uv run alembic upgrade head &> /dev/null; then
        echo "✅"
    else
        echo "⚠️  (no migrations or not configured)"
    fi
fi

# Initialize Redis namespaces
echo -n "  Initializing Redis namespaces... "
if docker-compose exec -T redis redis-cli <<EOF &> /dev/null
SELECT 0
SET pattern_stack:initialized "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
SET pattern_stack:cache:version "1.0"
EOF
then
    echo "✅"
else
    echo "⚠️  (had issues but continuing)"
fi

# Step 7: Show service status
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Session setup complete!"
echo ""
echo "📊 Services running:"
echo "  - PostgreSQL: localhost:5432"
echo "  - Redis: localhost:6379"
echo "  - MinIO API: http://localhost:9000"
echo "  - MinIO Console: http://localhost:9001"
echo ""
echo "🧪 Ready to run full test suite: make test"
echo "🔍 Ready to run linters: make lint"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
