#!/bin/bash

# Wait for local services to be ready
# Usage: ./scripts/wait-for-services.sh

set -e

echo "🔄 Waiting for services to be healthy..."

# Configuration
MAX_RETRIES=30
RETRY_INTERVAL=2

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check PostgreSQL
echo -n "Checking PostgreSQL... "
retries=0
while [ $retries -lt $MAX_RETRIES ]; do
    if docker-compose exec -T postgres pg_isready -U pattern_stack -d pattern_stack &>/dev/null; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    retries=$((retries + 1))
    if [ $retries -eq $MAX_RETRIES ]; then
        echo -e "${RED}✗${NC}"
        echo "PostgreSQL failed to become ready after $MAX_RETRIES attempts"
        exit 1
    fi
    sleep $RETRY_INTERVAL
done

# Check Redis
echo -n "Checking Redis... "
retries=0
while [ $retries -lt $MAX_RETRIES ]; do
    if docker-compose exec -T redis redis-cli ping &>/dev/null; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    retries=$((retries + 1))
    if [ $retries -eq $MAX_RETRIES ]; then
        echo -e "${RED}✗${NC}"
        echo "Redis failed to become ready after $MAX_RETRIES attempts"
        exit 1
    fi
    sleep $RETRY_INTERVAL
done

# Check MinIO
echo -n "Checking MinIO... "
retries=0
while [ $retries -lt $MAX_RETRIES ]; do
    if curl -f http://localhost:9000/minio/health/live &>/dev/null; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    retries=$((retries + 1))
    if [ $retries -eq $MAX_RETRIES ]; then
        echo -e "${RED}✗${NC}"
        echo "MinIO failed to become ready after $MAX_RETRIES attempts"
        exit 1
    fi
    sleep $RETRY_INTERVAL
done

echo -e "${GREEN}✅ All services are healthy!${NC}"
echo ""
echo "Service URLs:"
echo "  PostgreSQL: postgresql://pattern_stack:password@localhost:5432/pattern_stack"
echo "  Redis:      redis://localhost:6379"
echo "  MinIO API:  http://localhost:9000"
echo "  MinIO Console: http://localhost:9001 (minioadmin/minioadmin)"
