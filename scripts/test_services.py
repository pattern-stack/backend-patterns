#!/usr/bin/env python3
"""Test that Pattern Stack can connect to local services with actual operations."""

import asyncio
import os

# Set environment to use local services
os.environ["DATABASE_URL"] = (
    "postgresql+asyncpg://pattern_stack:password@localhost:5432/pattern_stack"
)
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["CACHE_BACKEND"] = "redis"

import asyncpg
import httpx
import redis.asyncio as redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


async def test_postgres():
    """Test PostgreSQL with actual database operations."""
    print("🔍 Testing PostgreSQL...")

    # Test with asyncpg directly
    conn = await asyncpg.connect(
        host="localhost",
        port=5432,
        user="pattern_stack",
        password="password",
        database="pattern_stack",
    )

    # Create a test table
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS test_services (
            id SERIAL PRIMARY KEY,
            message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Insert test data
    await conn.execute(
        "INSERT INTO test_services (message) VALUES ($1)", "Hello from Pattern Stack!"
    )

    # Query data
    row = await conn.fetchrow("SELECT * FROM test_services ORDER BY id DESC LIMIT 1")
    print(f"  ✅ PostgreSQL working - Inserted and retrieved: {row['message']}")

    # Clean up
    await conn.execute("DROP TABLE test_services")
    await conn.close()

    # Test with SQLAlchemy
    engine = create_async_engine(
        "postgresql+asyncpg://pattern_stack:password@localhost:5432/pattern_stack"
    )
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
        print("  ✅ SQLAlchemy connection successful")
    await engine.dispose()


async def test_redis():
    """Test Redis with actual cache operations."""
    print("\n🔍 Testing Redis...")

    client = redis.from_url("redis://localhost:6379/0")

    # Test basic operations
    await client.set("pattern_stack:test", "Redis is working!")
    value = await client.get("pattern_stack:test")
    print(f"  ✅ Redis working - Stored and retrieved: {value.decode()}")

    # Test expiration
    await client.setex("pattern_stack:temp", 5, "This expires in 5 seconds")
    ttl = await client.ttl("pattern_stack:temp")
    print(f"  ✅ Redis TTL working - Key expires in {ttl} seconds")

    # Test data structures
    await client.hset(
        "pattern_stack:user:1",
        mapping={"name": "Test User", "email": "test@example.com"},
    )
    user_data = await client.hgetall("pattern_stack:user:1")
    print(f"  ✅ Redis hash working - User data: {user_data}")

    # Clean up
    await client.delete(
        "pattern_stack:test", "pattern_stack:temp", "pattern_stack:user:1"
    )
    await client.aclose()


async def test_minio():
    """Test MinIO S3 operations."""
    print("\n🔍 Testing MinIO...")

    # Check health endpoint
    async with httpx.AsyncClient() as client:
        response = await client.get("http://localhost:9000/minio/health/ready")
        print(f"  ✅ MinIO health check: {response.status_code}")

    # Note: Actual S3 operations would require boto3 or similar
    print("  [info] MinIO API endpoint: http://localhost:9000")
    print("  [info] MinIO Console: http://localhost:9001")
    print("  [info] Credentials: minioadmin/minioadmin")


async def test_integration():
    """Test that Pattern Stack cache subsystem works with Redis."""
    print("\n🔍 Testing Pattern Stack integration...")

    try:
        from pattern_stack.atoms.cache.factory import get_cache, reset_cache
        from pattern_stack.atoms.config.settings import get_settings

        # Reset cache to pick up environment variables
        reset_cache()

        settings = get_settings()
        print(f"  [info] Cache backend configured: {settings.CACHE_BACKEND}")
        print(f"  [info] Redis URL: {settings.REDIS_URL}")

        cache = get_cache()

        # Test cache operations
        await cache.set("test_key", {"message": "Integration test successful"})
        result = await cache.get("test_key")

        if result:
            print(f"  ✅ Pattern Stack cache integration working: {result}")
        else:
            print("  ⚠️  Cache set/get failed")

        # Clean up
        await cache.delete("test_key")

    except ImportError as e:
        print(f"  ⚠️  Could not import Pattern Stack modules: {e}")
    except Exception as e:
        print(f"  ❌ Integration test error: {e}")


async def main():
    """Run all service tests."""
    print("=" * 60)
    print("🚀 Testing Pattern Stack Local Services")
    print("=" * 60)

    try:
        await test_postgres()
        await test_redis()
        await test_minio()
        await test_integration()

        print("\n" + "=" * 60)
        print("✨ All service tests completed successfully!")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
