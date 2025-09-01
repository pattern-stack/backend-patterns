#!/bin/bash
# Local CI Testing Script for Pattern Stack
# Tests the Docker-based CI environment locally before deploying

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.ci.yml"
COMPOSE_PROJECT_NAME="pattern-stack-ci-test"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[CI-TEST]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Function to run a test profile and capture results
run_test_profile() {
    local profile=$1
    local container_name=$2
    local timeout=${3:-300}  # Default 5 minutes

    print_status "Running $profile tests..."

    # Set unique project name to avoid conflicts
    export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME}-${profile}"

    # Cleanup any existing containers
    docker-compose -f $COMPOSE_FILE --profile $profile down -v --remove-orphans 2>/dev/null || true

    # Build the environment
    print_status "Building $profile environment..."
    docker-compose -f $COMPOSE_FILE build $container_name

    # Run the tests (handle timeout across platforms)
    if command -v timeout >/dev/null 2>&1; then
        # Linux timeout command
        TIMEOUT_CMD="timeout ${timeout}s"
    elif command -v gtimeout >/dev/null 2>&1; then
        # macOS with coreutils (brew install coreutils)
        TIMEOUT_CMD="gtimeout ${timeout}s"
    else
        # No timeout available, run without timeout
        TIMEOUT_CMD=""
        print_warning "No timeout command available, running without timeout"
    fi

    if $TIMEOUT_CMD docker-compose -f $COMPOSE_FILE --profile $profile up \
        --abort-on-container-exit --exit-code-from $container_name; then
        print_success "$profile tests passed!"

        # Try to copy results if they exist
        docker-compose -f $COMPOSE_FILE cp $container_name:/tmp/results/. ./test-results/$profile/ 2>/dev/null || {
            print_warning "Could not copy test results from $container_name"
        }

        return 0
    else
        print_error "$profile tests failed!"

        # Show container logs for debugging
        print_status "Container logs for debugging:"
        docker-compose -f $COMPOSE_FILE logs $container_name | tail -20

        return 1
    fi

    # Cleanup
    docker-compose -f $COMPOSE_FILE --profile $profile down -v --remove-orphans 2>/dev/null || true
}

# Function to show system information
show_system_info() {
    print_status "System Information:"
    echo "  OS: $(uname -s)"
    echo "  CPU cores: $(nproc 2>/dev/null || sysctl -n hw.ncpu)"
    echo "  Memory: $(free -h 2>/dev/null | head -2 | tail -1 || echo "N/A")"
    echo "  Docker: $(docker --version)"
    echo "  Docker Compose: $(docker-compose --version)"
    echo "  Current directory: $(pwd)"
    echo
}

# Function to check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."

    # Check if docker is available
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed or not in PATH"
        exit 1
    fi

    # Check if docker-compose is available
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi

    # Check if Docker daemon is running
    if ! docker info &> /dev/null; then
        print_error "Docker daemon is not running"
        exit 1
    fi

    # Check if compose file exists
    if [ ! -f "$COMPOSE_FILE" ]; then
        print_error "Docker Compose file not found: $COMPOSE_FILE"
        exit 1
    fi

    print_success "All prerequisites met!"
}

# Function to setup test environment
setup_test_environment() {
    print_status "Setting up test environment..."

    # Create results directory
    mkdir -p test-results/{unit,integration,benchmark,quality,architecture}

    # Cleanup any existing test containers
    docker-compose -f $COMPOSE_FILE down -v --remove-orphans 2>/dev/null || true

    # Remove any dangling volumes
    docker volume prune -f &>/dev/null || true

    print_success "Test environment ready!"
}

# Function to cleanup test environment
cleanup_test_environment() {
    print_status "Cleaning up test environment..."

    # Stop and remove all containers
    docker-compose -f $COMPOSE_FILE down -v --remove-orphans 2>/dev/null || true

    # Remove test images (optional)
    if [ "$CLEANUP_IMAGES" = "true" ]; then
        docker images "pattern-stack-ci*" -q | xargs -r docker rmi 2>/dev/null || true
    fi

    print_success "Cleanup completed!"
}

# Main testing function
run_all_tests() {
    local failed_tests=()

    print_status "Starting comprehensive CI test suite..."
    echo

    # Test each profile
    print_status "=== UNIT TESTS ==="
    if run_test_profile "unit" "unit-tests" 300; then
        echo
    else
        failed_tests+=("unit")
    fi

    print_status "=== INTEGRATION TESTS ==="
    if run_test_profile "integration" "integration-tests" 600; then
        echo
    else
        failed_tests+=("integration")
    fi

    print_status "=== CODE QUALITY CHECKS ==="
    if run_test_profile "quality" "code-quality" 300; then
        echo
    else
        failed_tests+=("quality")
    fi

    print_status "=== ARCHITECTURE VALIDATION ==="
    if run_test_profile "architecture" "architecture-tests" 300; then
        echo
    else
        failed_tests+=("architecture")
    fi

    # Only run benchmarks if requested (they take time and resources)
    if [ "$RUN_BENCHMARKS" = "true" ]; then
        print_status "=== BENCHMARK TESTS ==="
        if run_test_profile "benchmark" "benchmark-tests" 900; then
            echo
        else
            failed_tests+=("benchmark")
        fi
    else
        print_warning "Skipping benchmark tests (set RUN_BENCHMARKS=true to include them)"
    fi

    # Summary
    echo
    print_status "=== TEST SUMMARY ==="
    if [ ${#failed_tests[@]} -eq 0 ]; then
        print_success "🎉 All tests passed! CI environment is working correctly."
        return 0
    else
        print_error "❌ Some tests failed: ${failed_tests[*]}"
        return 1
    fi
}

# Function to run a single test profile
run_single_test() {
    local profile=$1

    case $profile in
        "unit")
            run_test_profile "unit" "unit-tests" 300
            ;;
        "integration")
            run_test_profile "integration" "integration-tests" 600
            ;;
        "benchmark")
            run_test_profile "benchmark" "benchmark-tests" 900
            ;;
        "quality")
            run_test_profile "quality" "code-quality" 300
            ;;
        "architecture")
            run_test_profile "architecture" "architecture-tests" 300
            ;;
        "dev")
            run_test_profile "dev" "dev-check" 180
            ;;
        *)
            print_error "Unknown test profile: $profile"
            print_status "Available profiles: unit, integration, benchmark, quality, architecture, dev"
            exit 1
            ;;
    esac
}

# Usage information
show_usage() {
    echo "Usage: $0 [OPTIONS] [COMMAND]"
    echo
    echo "Commands:"
    echo "  all                    Run all test profiles (default)"
    echo "  unit                   Run only unit tests"
    echo "  integration           Run only integration tests"
    echo "  benchmark             Run only benchmark tests"
    echo "  quality               Run only code quality checks"
    echo "  architecture          Run only architecture validation"
    echo "  dev                   Run quick development checks"
    echo "  cleanup               Clean up test environment only"
    echo
    echo "Options:"
    echo "  --with-benchmarks     Include benchmark tests in 'all' command"
    echo "  --cleanup-images      Remove Docker images after tests"
    echo "  --help               Show this help message"
    echo
    echo "Environment Variables:"
    echo "  RUN_BENCHMARKS=true   Include benchmark tests"
    echo "  CLEANUP_IMAGES=true   Remove images after cleanup"
    echo
    echo "Examples:"
    echo "  $0                    # Run all tests except benchmarks"
    echo "  $0 --with-benchmarks  # Run all tests including benchmarks"
    echo "  $0 unit              # Run only unit tests"
    echo "  $0 dev               # Quick development check"
}

# Parse command line arguments
COMMAND="all"
while [[ $# -gt 0 ]]; do
    case $1 in
        --with-benchmarks)
            export RUN_BENCHMARKS=true
            shift
            ;;
        --cleanup-images)
            export CLEANUP_IMAGES=true
            shift
            ;;
        --help|-h)
            show_usage
            exit 0
            ;;
        all|unit|integration|benchmark|quality|architecture|dev|cleanup)
            COMMAND=$1
            shift
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Trap to ensure cleanup on exit
trap cleanup_test_environment EXIT

# Main execution
main() {
    echo "🚀 Pattern Stack CI Local Testing"
    echo "================================="
    echo

    show_system_info
    check_prerequisites

    if [ "$COMMAND" = "cleanup" ]; then
        cleanup_test_environment
        exit 0
    fi

    setup_test_environment

    case $COMMAND in
        "all")
            run_all_tests
            ;;
        *)
            run_single_test "$COMMAND"
            ;;
    esac
}

# Run main function
main "$@"
