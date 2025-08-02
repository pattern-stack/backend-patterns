#!/bin/bash
# CI Runner Script - Exactly mimics GitHub Actions workflow
set -e

# Colors for output (like GitHub Actions)
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print section headers
print_section() {
    echo -e "\n${BLUE}==== $1 ====${NC}\n"
}

# Function to print success
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

# Function to print error
print_error() {
    echo -e "${RED}✗ $1${NC}"
}

# Start CI Pipeline
echo -e "${YELLOW}Starting CI Pipeline (GitHub Actions Simulation)${NC}"
echo "Python version: $(python --version)"
echo "Working directory: $(pwd)"
echo ""

# Track overall status
FAILED=0

# 1. Test Job (with coverage)
print_section "Running Tests with Coverage"
if uv run pytest --cov=pattern_stack --cov-report=xml --cov-report=term --cov-report=html; then
    print_success "Tests passed"
    
    # Generate coverage summary (like GitHub Actions)
    echo -e "\n${BLUE}Coverage Summary:${NC}"
    uv run coverage report
else
    print_error "Tests failed"
    FAILED=1
fi

# 2. Lint Job
print_section "Running Linter (Ruff)"
if uv run ruff check .; then
    print_success "Linting passed (no issues found)"
else
    print_error "Linting failed"
    FAILED=1
fi

print_section "Running Formatter Check (Ruff)"
if uv run ruff format --check .; then
    print_success "Format check passed"
else
    print_error "Format check failed (run 'make format' to fix)"
    FAILED=1
fi

# 3. Type Check Job
print_section "Running Type Checker (MyPy)"
if uv run mypy pattern_stack; then
    print_success "Type checking passed"
else
    print_error "Type checking failed"
    FAILED=1
fi

# 4. Architecture Check Job
print_section "Running Architecture Validation"
if uv run python -m pattern_stack.cli.validate --verbose; then
    print_success "Architecture validation passed"
else
    print_error "Architecture validation failed"
    FAILED=1
fi

# 5. Performance Benchmarks (only if requested)
if [ "$RUN_BENCHMARKS" = "true" ]; then
    print_section "Running Performance Benchmarks"
    if uv run pytest tests/test_performance_benchmarks.py -v --benchmark-only --benchmark-json=benchmark_results.json; then
        print_success "Benchmarks completed"
        
        # Show benchmark results
        if [ -f benchmark_results.json ]; then
            echo -e "\n${BLUE}Benchmark Results:${NC}"
            python -c "
import json
with open('benchmark_results.json') as f:
    data = json.load(f)
    for bench in data.get('benchmarks', []):
        print(f\"  {bench['name']}: {bench['stats']['mean']:.4f}s (±{bench['stats']['stddev']:.4f}s)\")
"
        fi
    else
        print_error "Benchmarks failed"
        FAILED=1
    fi
fi

# Final Summary
echo ""
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}    All CI checks passed! 🎉${NC}"
    echo -e "${GREEN}========================================${NC}"
else
    echo -e "${RED}========================================${NC}"
    echo -e "${RED}    CI checks failed! ❌${NC}"
    echo -e "${RED}========================================${NC}"
    exit 1
fi