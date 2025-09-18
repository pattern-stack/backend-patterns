"""FastAPI application for Finance Tracker.

This module creates the main FastAPI application with all routers
and necessary configuration for the finance tracker demo.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager.

    Handles startup and shutdown events for the FastAPI application.
    Currently minimal as database connections are handled per-request.
    """
    # Startup
    yield
    # Shutdown


app = FastAPI(
    title="Finance Tracker API",
    description="Pattern Stack Finance Tracker Demo - Showcasing Atomic Architecture",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root() -> JSONResponse:
    """Root endpoint providing API information."""
    return JSONResponse(
        {
            "message": "Finance Tracker API",
            "version": "1.0.0",
            "description": "Pattern Stack Finance Tracker Demo",
            "docs": "/docs",
            "health": "/health",
        }
    )


@app.get("/health")
async def health_check() -> JSONResponse:
    """Health check endpoint."""
    return JSONResponse({"status": "healthy", "service": "finance-tracker-api"})


# Import routers after app creation to avoid circular imports
from examples.finance_tracker.organisms.api.routers import (  # noqa: E402
    accounts,
    categories,
    finance_users,
    households,
    transactions,
    user_accounts,
    user_households,
)

# Include all routers
app.include_router(households.router, prefix="/api/households", tags=["households"])

app.include_router(finance_users.router, prefix="/api/users", tags=["users"])

app.include_router(accounts.router, prefix="/api/accounts", tags=["accounts"])

app.include_router(categories.router, prefix="/api/categories", tags=["categories"])

app.include_router(
    transactions.router, prefix="/api/transactions", tags=["transactions"]
)

app.include_router(
    user_households.router, prefix="/api/memberships", tags=["memberships"]
)

app.include_router(user_accounts.router, prefix="/api/ownership", tags=["ownership"])
