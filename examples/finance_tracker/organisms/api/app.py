"""FastAPI application for Finance Tracker.

This module creates the main FastAPI application with all routers
and necessary configuration for the finance tracker demo.

Demonstrates using Pattern Stack's application factory for a best-practice setup.
"""

from fastapi.responses import JSONResponse

from pattern_stack.atoms.app import create_app

# Create pre-configured FastAPI app using Pattern Stack's factory
# This provides: CORS, logging, health endpoints, exception handlers, etc.
app = create_app()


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
            "ready": "/ready",
        }
    )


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
