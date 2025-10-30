#!/usr/bin/env python3
"""Start the Finance Tracker API server.

Usage:
    python scripts/start_server.py [--port PORT] [--reload] [--log-level LEVEL]
"""

import argparse
import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import uvicorn


def main():
    """Start the FastAPI server."""
    parser = argparse.ArgumentParser(description="Start Finance Tracker API server")
    parser.add_argument(
        "--port", type=int, default=8000, help="Port to run server on (default: 8000)"
    )
    parser.add_argument(
        "--host", type=str, default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--reload", action="store_true", help="Enable auto-reload on code changes"
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="info",
        choices=["critical", "error", "warning", "info", "debug"],
        help="Logging level (default: info)",
    )
    parser.add_argument(
        "--no-access-log", action="store_true", help="Disable access log"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("🏦 Finance Tracker API Server")
    print("=" * 70)
    print(f"📍 API: http://{args.host}:{args.port}")
    print(f"📚 Docs: http://localhost:{args.port}/docs")
    print(f"🔧 ReDoc: http://localhost:{args.port}/redoc")
    print(f"🔍 Log Level: {args.log_level.upper()}")
    if args.reload:
        print("🔄 Auto-reload: ENABLED")
    print("=" * 70)
    print("\n💡 Press CTRL+C to stop the server\n")

    uvicorn.run(
        "examples.finance_tracker.organisms.api.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level,
        access_log=not args.no_access_log,
    )


if __name__ == "__main__":
    main()
