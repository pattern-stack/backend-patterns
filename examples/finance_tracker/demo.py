#!/usr/bin/env python
"""Finance Tracker Demo Application Launcher.

A simple launcher script for the Finance Tracker demo API server.
This script initializes the database, optionally seeds demo data,
and starts the FastAPI server.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import pattern_stack
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import uvicorn
from sqlalchemy.ext.asyncio import create_async_engine

from examples.finance_tracker.config.settings import settings
from pattern_stack.atoms.data.database import Base


async def init_database():
    """Initialize the database schema."""
    print(f"🔧 Initializing database: {settings.DATABASE_URL.split('@')[-1]}")

    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
    )

    async with engine.begin() as conn:
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()
    print("✅ Database initialized successfully")


async def seed_demo_data():
    """Seed initial demo data (placeholder for future implementation)."""
    if not settings.DEMO_SEED_DATA:
        print(
            "i  Demo data seeding disabled (set FINANCE_TRACKER_DEMO_SEED_DATA=true to enable)"
        )
        return

    print("🌱 Seeding demo data...")
    # TODO: Implement in BE-50 or separate ticket
    # This will create sample households, users, accounts, categories, and transactions
    print("⚠️  Demo data seeding not yet implemented (coming in BE-50)")


def print_startup_banner():
    """Print a nice startup banner with access information."""
    print("\n" + "=" * 60)
    print("🏦 Finance Tracker Demo Application")
    print("=" * 60)
    print(f"📊 Version: {settings.APP_VERSION}")
    print(f"🌍 Environment: {settings.ENVIRONMENT}")
    print(f"🔧 Debug Mode: {settings.DEBUG}")
    print("-" * 60)


def print_access_info():
    """Print API access information."""
    print("\n" + "=" * 60)
    print("🚀 Server started successfully!")
    print("-" * 60)
    print(f"📍 API: http://{settings.HOST}:{settings.PORT}")
    print(f"📚 Docs: http://{settings.HOST}:{settings.PORT}/docs")
    print(f"🔧 ReDoc: http://{settings.HOST}:{settings.PORT}/redoc")
    if settings.DEMO_MODE:
        print("-" * 60)
        print("👤 Demo Credentials:")
        print(f"   Email: {settings.DEMO_USER_EMAIL}")
        print(f"   Password: {settings.DEMO_USER_PASSWORD}")
    print("=" * 60)
    print("\n💡 Press CTRL+C to stop the server\n")


async def main():
    """Main entry point for the demo application."""
    print_startup_banner()

    # Initialize database
    try:
        await init_database()
    except Exception as e:
        print(f"❌ Failed to initialize database: {e}")
        print("💡 Make sure PostgreSQL is running and the database exists:")
        print(f"   createdb {settings.DATABASE_URL.split('/')[-1]}")
        return 1

    # Seed demo data if enabled
    await seed_demo_data()

    # Print access information
    print_access_info()

    # Start the FastAPI server
    # Note: In a real implementation, we'd import the app from organisms.api
    # For now, we'll create a minimal app inline
    from fastapi import FastAPI

    app = FastAPI(
        title=settings.API_TITLE,
        description=settings.API_DESCRIPTION,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "message": "Welcome to Finance Tracker Demo",
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "demo_mode": settings.DEMO_MODE,
        }

    @app.get("/health")
    async def health():
        """Health check endpoint."""
        return {"status": "healthy", "app": settings.APP_NAME}

    # Run the server
    config = uvicorn.Config(
        app,
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD and settings.ENVIRONMENT == "development",
        log_level=settings.LOG_LEVEL.lower(),
    )
    server = uvicorn.Server(config)
    await server.serve()

    return 0


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down gracefully...")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)
