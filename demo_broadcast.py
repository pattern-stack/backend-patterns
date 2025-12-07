#!/usr/bin/env python
"""
Broadcast Demo - Visualize the broadcast subsystem in action!

EASY MODE (requires tmux):
  python demo_broadcast.py tmux

MANUAL MODE (3 separate terminals):
  Terminal 1:  python demo_broadcast.py monitor
  Terminal 2:  python demo_broadcast.py subscribe
  Terminal 3:  python demo_broadcast.py send
"""

import asyncio
import os
import subprocess
import sys

REDIS_URL = "redis://localhost:6379/0"
CHANNEL_PREFIX = "demo"
SCRIPT_PATH = os.path.abspath(__file__)


async def monitor():
    """Watch raw Redis commands."""
    print("👁️  REDIS MONITOR - Watching all Redis commands...")
    print("=" * 50)
    print()

    # Check if Redis container is running
    result = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", "pattern-stack-redis"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or result.stdout.strip() != "true":
        print("❌ Redis container 'pattern-stack-redis' is not running.")
        print("   Start it with: make services-up")
        print()
        sys.exit(1)

    subprocess.run(
        ["docker", "exec", "-it", "pattern-stack-redis", "redis-cli", "MONITOR"]
    )


async def subscribe():
    """Subscribe and wait for events."""
    from pattern_stack.atoms.broadcast.backends.redis import RedisBroadcastBackend

    print("👂 SUBSCRIBER - Waiting for events on 'orders' channel...")
    print("=" * 50)
    print()

    backend = RedisBroadcastBackend(REDIS_URL, CHANNEL_PREFIX)

    async def handler(event_type, payload):
        print(f"🔔 RECEIVED: {event_type}")
        print(f"   Payload: {payload}")
        print()

    await backend.subscribe("orders", handler)
    print("✓ Subscribed! Waiting for messages...\n")

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
        await backend.close()


async def send():
    """Interactive sender - press Enter to send events."""
    from pattern_stack.atoms.broadcast.backends.redis import RedisBroadcastBackend

    print("📤 SENDER - Press Enter to send events, 'q' to quit")
    print("=" * 50)
    print()

    backend = RedisBroadcastBackend(REDIS_URL, CHANNEL_PREFIX)

    events = [
        ("order.created", {"id": "ORD-001", "customer": "Alice", "total": 99.99}),
        ("order.paid", {"id": "ORD-001", "method": "credit_card"}),
        ("order.shipped", {"id": "ORD-001", "carrier": "FedEx", "tracking": "123456"}),
        ("order.delivered", {"id": "ORD-001", "signed_by": "Alice"}),
    ]

    i = 0
    try:
        while True:
            event_type, payload = events[i % len(events)]
            print(f"Next event: {event_type}")
            user_input = input("Press Enter to send (or 'q' to quit): ")

            if user_input.lower() == "q":
                break

            await backend.broadcast("orders", event_type, payload)
            print(f"✅ Sent: {event_type} -> {payload}\n")
            i += 1
    except (KeyboardInterrupt, EOFError):
        pass

    await backend.close()
    print("👋 Done!")

    # Kill tmux session if running inside one
    if os.environ.get("TMUX"):
        subprocess.run(
            ["tmux", "kill-session", "-t", "broadcast-demo"], capture_output=True
        )


def launch_tmux():
    """Launch all three panes in tmux."""
    import shutil

    # Check if tmux is available
    if not shutil.which("tmux"):
        print("❌ tmux not found. Install with: brew install tmux")
        sys.exit(1)

    session_name = "broadcast-demo"
    working_dir = os.path.dirname(SCRIPT_PATH)

    # Kill existing session if it exists
    subprocess.run(["tmux", "kill-session", "-t", session_name], capture_output=True)

    # Create new session with monitor pane
    subprocess.run(
        [
            "tmux",
            "new-session",
            "-d",
            "-s",
            session_name,
            "-c",
            working_dir,
            "-n",
            "broadcast",
            f"python {SCRIPT_PATH} monitor",
        ]
    )

    # Split horizontally and run subscriber
    subprocess.run(
        [
            "tmux",
            "split-window",
            "-h",
            "-t",
            session_name,
            "-c",
            working_dir,
            f"python {SCRIPT_PATH} subscribe",
        ]
    )

    # Split the right pane vertically and run sender
    subprocess.run(
        [
            "tmux",
            "split-window",
            "-v",
            "-t",
            session_name,
            "-c",
            working_dir,
            f"python {SCRIPT_PATH} send",
        ]
    )

    # Make panes more even
    subprocess.run(["tmux", "select-layout", "-t", session_name, "main-vertical"])

    # Add pane titles (tmux 3.0+)
    subprocess.run(
        ["tmux", "select-pane", "-t", f"{session_name}:0.0", "-T", "REDIS MONITOR"]
    )
    subprocess.run(
        ["tmux", "select-pane", "-t", f"{session_name}:0.1", "-T", "SUBSCRIBER"]
    )
    subprocess.run(["tmux", "select-pane", "-t", f"{session_name}:0.2", "-T", "SENDER"])

    # Focus on sender pane
    subprocess.run(["tmux", "select-pane", "-t", f"{session_name}:0.2"])

    # Attach to session
    print("🚀 Launching tmux session...")
    print(
        "   Tip: Press Ctrl+B then D to detach, 'tmux attach -t broadcast-demo' to reattach"
    )
    print()
    os.execvp("tmux", ["tmux", "attach", "-t", session_name])


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("Commands:")
        print("  tmux       - Launch all 3 panes in tmux (easiest!)")
        print("  monitor    - Watch raw Redis commands")
        print("  subscribe  - Listen for broadcast events")
        print("  send       - Interactively send events")
        print()
        sys.exit(1)

    cmd = sys.argv[1].lower()

    if cmd == "tmux":
        launch_tmux()
    elif cmd == "monitor":
        asyncio.run(monitor())
    elif cmd == "subscribe":
        asyncio.run(subscribe())
    elif cmd == "send":
        asyncio.run(send())
    else:
        print(f"Unknown command: {cmd}")
        print("Use: tmux, monitor, subscribe, or send")
        sys.exit(1)


if __name__ == "__main__":
    main()
