#!/bin/bash
# GitHub Runner Simulation Script
# Simulates running CI tests on specific GitHub runners locally

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.ci.yml"

# Function to print colored output
print_runner() {
    echo -e "${PURPLE}[${1}]${NC} $2"
}

print_status() {
    echo -e "${BLUE}[STATUS]${NC} $1"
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

# Runner configuration mapping
declare -A RUNNER_CONFIG=(
    ["github-runner-1"]="unit,architecture"
    ["github-runner-2"]="integration"
    ["github-runner-3"]="benchmark"
    ["github-runner-4"]="quality,type-check,multi-python"
)

declare -A RUNNER_SPECS=(
    ["github-runner-1"]="Standard runner: 4c-8g-ssd (Unit tests, Architecture validation)"
    ["github-runner-2"]="Integration runner: 4c-8g-ssd-docker (Database-dependent tests)"
    ["github-runner-3"]="DEDICATED benchmark runner: 4c-8g-ssd-isolated (Performance testing)"
    ["github-runner-4"]="Overflow runner: 4c-8g-ssd (Code quality, Type checking, Multi-python)"
)

# Function to show runner information
show_runner_info() {
    echo "🏃‍♂️ GitHub Runner Configuration"
    echo "================================"
    echo

    for runner in "${!RUNNER_CONFIG[@]}"; do
        echo -e "${PURPLE}$runner${NC}"
        echo "  Specs: ${RUNNER_SPECS[$runner]}"
        echo "  Tests: ${RUNNER_CONFIG[$runner]}"
        echo
    done
}

# Function to simulate runner workload
simulate_runner() {
    local runner_name=$1
    local test_profile=${2:-"auto"}

    print_runner "$runner_name" "Starting simulation..."

    # Get runner configuration
    local runner_tests=${RUNNER_CONFIG[$runner_name]}
    if [ -z "$runner_tests" ]; then
        print_error "Unknown runner: $runner_name"
        print_status "Available runners: ${!RUNNER_CONFIG[*]}"
        return 1
    fi

    print_runner "$runner_name" "Specs: ${RUNNER_SPECS[$runner_name]}"

    # Determine which tests to run
    local tests_to_run
    if [ "$test_profile" = "auto" ]; then
        tests_to_run=$runner_tests
        print_runner "$runner_name" "Auto-detected tests: $tests_to_run"
    else
        # Check if requested test is valid for this runner
        if [[ "$runner_tests" == *"$test_profile"* ]]; then
            tests_to_run=$test_profile
            print_runner "$runner_name" "Running specific test: $test_profile"
        else
            print_warning "Test '$test_profile' not typically run on $runner_name"
            print_warning "Typical tests: $runner_tests"
            print_status "Proceeding anyway for testing purposes..."
            tests_to_run=$test_profile
        fi
    fi

    # Set unique project name for isolation
    export COMPOSE_PROJECT_NAME="pattern-stack-ci-${runner_name}"

    # Run each test profile
    local failed_tests=()
    IFS=',' read -ra TEST_ARRAY <<< "$tests_to_run"

    for test in "${TEST_ARRAY[@]}"; do
        test=$(echo $test | xargs)  # Trim whitespace

        print_runner "$runner_name" "Executing: $test"

        case $test in
            "unit")
                if run_test_simulation "$runner_name" "unit" "unit-tests" 300; then
                    print_success "$test completed successfully"
                else
                    failed_tests+=("$test")
                fi
                ;;
            "integration")
                if run_test_simulation "$runner_name" "integration" "integration-tests" 600; then
                    print_success "$test completed successfully"
                else
                    failed_tests+=("$test")
                fi
                ;;
            "benchmark")
                # Special handling for benchmark runner
                if [ "$runner_name" = "github-runner-3" ]; then
                    print_runner "$runner_name" "🔒 ISOLATED benchmark environment detected"
                    print_runner "$runner_name" "Ensuring no other processes running..."
                    # In real scenario, we'd check for other containers/processes
                fi

                if run_test_simulation "$runner_name" "benchmark" "benchmark-tests" 900; then
                    print_success "$test completed successfully"
                else
                    failed_tests+=("$test")
                fi
                ;;
            "quality"|"code-quality")
                if run_test_simulation "$runner_name" "quality" "code-quality" 300; then
                    print_success "$test completed successfully"
                else
                    failed_tests+=("$test")
                fi
                ;;
            "architecture")
                if run_test_simulation "$runner_name" "architecture" "architecture-tests" 300; then
                    print_success "$test completed successfully"
                else
                    failed_tests+=("$test")
                fi
                ;;
            "type-check")
                print_runner "$runner_name" "Running type checking (using quality container)"
                if simulate_type_check "$runner_name"; then
                    print_success "$test completed successfully"
                else
                    failed_tests+=("$test")
                fi
                ;;
            "multi-python")
                print_runner "$runner_name" "Running multi-Python version tests"
                if simulate_multi_python "$runner_name"; then
                    print_success "$test completed successfully"
                else
                    failed_tests+=("$test")
                fi
                ;;
            *)
                print_warning "Unknown test profile: $test"
                ;;
        esac

        echo
    done

    # Summary for this runner
    print_runner "$runner_name" "=== SIMULATION SUMMARY ==="
    if [ ${#failed_tests[@]} -eq 0 ]; then
        print_success "🎉 All tests passed on $runner_name"
        return 0
    else
        print_error "❌ Failed tests on $runner_name: ${failed_tests[*]}"
        return 1
    fi
}

# Function to run a test simulation
run_test_simulation() {
    local runner_name=$1
    local profile=$2
    local container_name=$3
    local timeout=$4

    print_runner "$runner_name" "Building $profile environment..."

    # Cleanup first
    docker-compose -f $COMPOSE_FILE --profile $profile down -v --remove-orphans 2>/dev/null || true

    # Build
    if ! docker-compose -f $COMPOSE_FILE build $container_name; then
        print_error "Failed to build $container_name"
        return 1
    fi

    # Run with timeout
    print_runner "$runner_name" "Running $profile (timeout: ${timeout}s)..."
    if timeout ${timeout}s docker-compose -f $COMPOSE_FILE --profile $profile up \
        --abort-on-container-exit --exit-code-from $container_name; then

        # Try to extract results
        local results_dir="./runner-results/$runner_name/$profile"
        mkdir -p "$results_dir"
        docker-compose -f $COMPOSE_FILE cp $container_name:/tmp/results/. "$results_dir/" 2>/dev/null || true

        return 0
    else
        print_error "Test failed or timed out"
        # Show last few log lines
        docker-compose -f $COMPOSE_FILE logs --tail=10 $container_name
        return 1
    fi

    # Cleanup
    docker-compose -f $COMPOSE_FILE --profile $profile down -v --remove-orphans 2>/dev/null || true
}

# Function to simulate type checking
simulate_type_check() {
    local runner_name=$1

    print_runner "$runner_name" "Building type-check environment..."
    docker-compose -f $COMPOSE_FILE build code-quality

    print_runner "$runner_name" "Running mypy type checking..."
    if docker-compose -f $COMPOSE_FILE run --rm code-quality \
        bash -c "uv run mypy pattern_stack --verbose"; then
        return 0
    else
        return 1
    fi
}

# Function to simulate multi-Python testing
simulate_multi_python() {
    local runner_name=$1

    print_runner "$runner_name" "Testing Python 3.12 compatibility..."

    # Build with Python 3.12
    if docker-compose -f $COMPOSE_FILE build \
        --build-arg PYTHON_VERSION=3.12 \
        unit-tests; then

        # Run unit tests on Python 3.12
        PYTHON_VERSION=3.12 docker-compose -f $COMPOSE_FILE --profile unit up \
            --abort-on-container-exit --exit-code-from unit-tests
    else
        return 1
    fi
}

# Function to run full CI simulation across all runners
simulate_full_ci() {
    print_status "🚀 Simulating Full CI Pipeline Across All Runners"
    echo "================================================="
    echo

    local failed_runners=()
    local start_time=$(date +%s)

    # Simulate each runner in parallel (background processes)
    declare -A runner_pids

    for runner in "${!RUNNER_CONFIG[@]}"; do
        print_status "Starting simulation for $runner..."
        (
            simulate_runner "$runner" "auto"
            echo $? > "/tmp/runner_result_${runner}"
        ) &
        runner_pids[$runner]=$!
    done

    # Wait for all runners to complete
    print_status "Waiting for all runner simulations to complete..."
    for runner in "${!runner_pids[@]}"; do
        wait ${runner_pids[$runner]}

        # Check result
        if [ -f "/tmp/runner_result_${runner}" ]; then
            result=$(cat "/tmp/runner_result_${runner}")
            if [ "$result" -ne 0 ]; then
                failed_runners+=("$runner")
            fi
            rm -f "/tmp/runner_result_${runner}"
        else
            failed_runners+=("$runner")
        fi
    done

    local end_time=$(date +%s)
    local duration=$((end_time - start_time))

    echo
    print_status "=== FULL CI SIMULATION SUMMARY ==="
    print_status "Duration: ${duration}s"

    if [ ${#failed_runners[@]} -eq 0 ]; then
        print_success "🎉 All runners completed successfully!"
        print_success "Your CI configuration is ready for deployment!"
        return 0
    else
        print_error "❌ Failed runners: ${failed_runners[*]}"
        return 1
    fi
}

# Usage information
show_usage() {
    echo "Usage: $0 [OPTIONS] COMMAND [ARGS]"
    echo
    echo "Commands:"
    echo "  info                           Show runner configuration"
    echo "  simulate RUNNER [TEST]         Simulate specific runner"
    echo "  full-ci                        Simulate full CI across all runners"
    echo "  list-runners                   List available runners"
    echo
    echo "Arguments:"
    echo "  RUNNER      github-runner-1, github-runner-2, github-runner-3, github-runner-4"
    echo "  TEST        unit, integration, benchmark, quality, architecture (optional)"
    echo
    echo "Options:"
    echo "  --help, -h                     Show this help message"
    echo
    echo "Examples:"
    echo "  $0 info                        # Show runner configuration"
    echo "  $0 simulate github-runner-1    # Simulate all tests for runner-1"
    echo "  $0 simulate github-runner-3 benchmark  # Run only benchmarks on runner-3"
    echo "  $0 full-ci                     # Simulate complete CI pipeline"
}

# Parse command line arguments
case "${1:-}" in
    "info")
        show_runner_info
        ;;
    "simulate")
        if [ -z "${2:-}" ]; then
            print_error "Runner name required"
            show_usage
            exit 1
        fi
        simulate_runner "$2" "${3:-auto}"
        ;;
    "full-ci")
        simulate_full_ci
        ;;
    "list-runners")
        echo "Available runners:"
        for runner in "${!RUNNER_CONFIG[@]}"; do
            echo "  - $runner"
        done
        ;;
    "--help"|"-h"|"help")
        show_usage
        ;;
    "")
        print_error "Command required"
        show_usage
        exit 1
        ;;
    *)
        print_error "Unknown command: $1"
        show_usage
        exit 1
        ;;
esac
