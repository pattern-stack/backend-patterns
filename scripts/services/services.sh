#!/bin/bash
# Pattern Stack Services Management Script
# This script provides a shell interface to the Python service management system

set -e

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/../.." && pwd )"

# Change to project root
cd "$PROJECT_ROOT"

# Check if uv is available
if command -v uv &> /dev/null; then
    PYTHON_CMD="uv run python"
else
    PYTHON_CMD="python"
fi

# Run the Python CLI with all arguments passed through
exec $PYTHON_CMD -m pattern_stack.organisms.cli.services "$@"