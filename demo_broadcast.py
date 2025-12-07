#!/usr/bin/env python
"""
Broadcast Demo - Run in 3 terminals to see it in action!

Terminal 1:  python demo_broadcast.py monitor
Terminal 2:  python demo_broadcast.py subscribe
Terminal 3:  python demo_broadcast.py send
"""

import asyncio
import sys
import subprocess


REDIS_URL = "redis://localhost:6379/0"
CHANNEL_PREFIX = "demo"


async def monitor():
    """Watch raw Redis commands."""
    print("👁️  REDIS MONITOR - Watching all Redis commands...")
    print("=" * 50)
    print()
    subprocess.run(["docker", "exec", "-it", "pattern-stack-redis", "redis-cli", "MONITOR"])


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
    while True:
        event_type, payload = events[i % len(events)]
        print(f"Next event: {event_type}")
        user_input = input("Press Enter to send (or 'q' to quit): ")

        if user_input.lower() == 'q':
            break

        await backend.broadcast("orders", event_type, payload)
        print(f"✅ Sent: {event_type} -> {payload}\n")
        i += 1

    await backend.close()
    print("👋 Done!")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("Commands:")
        print("  monitor    - Watch raw Redis commands")
        print("  subscribe  - Listen for broadcast events")
        print("  send       - Interactively send events")
        print()
        sys.exit(1)

    cmd = sys.argv[1].lower()

    if cmd == "monitor":
        asyncio.run(monitor())
    elif cmd == "subscribe":
        asyncio.run(subscribe())
    elif cmd == "send":
        asyncio.run(send())
    else:
        print(f"Unknown command: {cmd}")
        print("Use: monitor, subscribe, or send")
        sys.exit(1)


if __name__ == "__main__":
    main()
