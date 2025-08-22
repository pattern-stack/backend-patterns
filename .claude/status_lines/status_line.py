#!/usr/bin/env python3
"""
Custom status line for Claude Code that shows:
- Model name
- Current directory
- Git branch and status
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# ANSI color codes
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# Colors
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
MAGENTA = "\033[35m"
BLUE = "\033[34m"
WHITE = "\033[37m"


def get_git_info(cwd: str) -> dict[str, Any]:
    """Get git branch and status information."""
    try:
        # Get current branch
        branch_result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=1,
        )
        branch = branch_result.stdout.strip() if branch_result.returncode == 0 else None

        # Get git status
        status_result = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=1,
        )

        if status_result.returncode == 0:
            status_lines = (
                status_result.stdout.strip().split("\n")
                if status_result.stdout.strip()
                else []
            )
            modified = sum(1 for line in status_lines if line.startswith((" M", "M")))
            untracked = sum(1 for line in status_lines if line.startswith("??"))
            staged = sum(1 for line in status_lines if line[0] in "MADRC")

            is_clean = len(status_lines) == 0
        else:
            modified = untracked = staged = 0
            is_clean = True

        return {
            "branch": branch,
            "is_clean": is_clean,
            "modified": modified,
            "untracked": untracked,
            "staged": staged,
        }
    except Exception:
        return {
            "branch": None,
            "is_clean": True,
            "modified": 0,
            "untracked": 0,
            "staged": 0,
        }


def generate_status_line(data: dict[str, Any]) -> str:
    """Generate a formatted status line."""
    model = data.get("model", "Unknown")
    cwd = data.get("cwd", os.getcwd())

    # Get git info
    git_info = get_git_info(cwd)

    # Format current directory (show last 2 parts)
    path_parts = Path(cwd).parts
    short_path = "/".join(path_parts[-2:]) if len(path_parts) > 2 else cwd

    # Build status line components
    components = []

    # Model indicator
    components.append(f"{CYAN}🤖 {model}{RESET}")

    # Directory
    components.append(f"{BLUE}📁 {short_path}{RESET}")

    # Git info
    if git_info["branch"]:
        branch = git_info["branch"]

        # Branch color based on status
        if git_info["is_clean"]:
            branch_color = GREEN
            status_symbol = "✓"
        else:
            branch_color = YELLOW
            status_symbol = "●"

        git_status = f"{branch_color}🌿 {branch} {status_symbol}{RESET}"

        # Add file counts if there are changes
        if not git_info["is_clean"]:
            counts = []
            if git_info["staged"] > 0:
                counts.append(f"{GREEN}+{git_info['staged']}{RESET}")
            if git_info["modified"] > 0:
                counts.append(f"{YELLOW}~{git_info['modified']}{RESET}")
            if git_info["untracked"] > 0:
                counts.append(f"{RED}?{git_info['untracked']}{RESET}")

            if counts:
                git_status += f" [{' '.join(counts)}]"

        components.append(git_status)

    # Timestamp
    timestamp = datetime.now(tz=datetime.timezone.utc).strftime("%H:%M")
    components.append(f"{DIM}{WHITE}🕐 {timestamp}{RESET}")

    # Join with separator
    status_line = f" {DIM}│{RESET} ".join(components)

    return f"{BOLD}[{RESET} {status_line} {BOLD}]{RESET}"


def log_status_line(data: dict[str, Any], status_line: str) -> None:
    """Log status line event to a file."""
    log_dir = Path.home() / ".claude" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "status_line.json"

    event = {
        "timestamp": datetime.now(tz=datetime.timezone.utc).isoformat(),
        "input": data,
        "output": status_line,
        "git_info": get_git_info(data.get("cwd", os.getcwd())),
    }

    # Append to log file
    try:
        if log_file.exists():
            with open(log_file) as f:
                logs = json.load(f)
        else:
            logs = []

        logs.append(event)

        # Keep only last 100 entries
        logs = logs[-100:]

        with open(log_file, "w") as f:
            json.dump(logs, f, indent=2)
    except Exception:
        pass  # Silently fail logging


def main():
    """Main entry point."""
    try:
        # Read input from stdin
        input_data = sys.stdin.read()

        # Parse JSON input
        data = json.loads(input_data) if input_data.strip() else {}

        # Generate status line
        status_line = generate_status_line(data)

        # Log the event (optional)
        # log_status_line(data, status_line)

        # Output the status line
        print(status_line)

    except Exception as e:
        # On error, output a simple status line
        print(f"{RED}[Status Line Error: {e!s}]{RESET}")
        sys.exit(0)


if __name__ == "__main__":
    main()
