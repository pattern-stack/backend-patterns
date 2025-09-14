#!/usr/bin/env python3
"""Check if local development services are running and healthy."""

import asyncio
import sys

import asyncpg
import httpx
import redis.asyncio as redis


async def check_postgres(
    url: str = "postgresql://pattern_stack:password@localhost:5432/pattern_stack",
) -> tuple[bool, str]:
    """Check PostgreSQL connectivity."""
    try:
        # Parse the URL to get connection params
        # Format: postgresql://user:password@host:port/database
        parts = url.replace("postgresql://", "").split("@")
        user_pass = parts[0].split(":")
        host_port_db = parts[1].split("/")
        host_port = host_port_db[0].split(":")

        conn = await asyncpg.connect(
            host=host_port[0],
            port=int(host_port[1]),
            user=user_pass[0],
            password=user_pass[1],
            database=host_port_db[1],
            timeout=5,
        )
        await conn.fetchval("SELECT 1")
        await conn.close()
        return True, "PostgreSQL is healthy"
    except Exception as e:
        return False, f"PostgreSQL error: {e}"


async def check_redis(url: str = "redis://localhost:6379") -> tuple[bool, str]:
    """Check Redis connectivity."""
    try:
        client = redis.from_url(url, socket_connect_timeout=5)
        await client.ping()
        await client.aclose()
        return True, "Redis is healthy"
    except Exception as e:
        return False, f"Redis error: {e}"


async def check_minio(url: str = "http://localhost:9000") -> tuple[bool, str]:
    """Check MinIO connectivity."""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{url}/minio/health/live")
            if response.status_code == 200:
                return True, "MinIO is healthy"
            return False, f"MinIO returned status {response.status_code}"
    except Exception as e:
        return False, f"MinIO error: {e}"


async def check_all_services() -> dict[str, tuple[bool, str]]:
    """Check all services concurrently."""
    results = await asyncio.gather(
        check_postgres(), check_redis(), check_minio(), return_exceptions=False
    )

    return {"PostgreSQL": results[0], "Redis": results[1], "MinIO": results[2]}


async def main():
    """Main entry point."""
    print("🔍 Checking local development services...\n")

    results = await check_all_services()

    all_healthy = True
    for service, (healthy, message) in results.items():
        status = "✅" if healthy else "❌"
        print(f"{status} {service}: {message}")
        if not healthy:
            all_healthy = False

    if all_healthy:
        print("\n✨ All services are healthy!")
        print("\nService URLs:")
        print(
            "  PostgreSQL: postgresql://pattern_stack:password@localhost:5432/pattern_stack"
        )
        print("  Redis:      redis://localhost:6379")
        print("  MinIO API:  http://localhost:9000")
        print("  MinIO Console: http://localhost:9001 (minioadmin/minioadmin)")
        return 0
    print("\n⚠️  Some services are not healthy. Run 'make services-up' to start them.")
    return 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
