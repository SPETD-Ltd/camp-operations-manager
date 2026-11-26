import os

from fastapi import FastAPI, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api import (
    audit, auth, companies, employees, assignments, attendance, overtime, membership_roles,
    organisation, roles, users, sync, compensation,
)
from app.database import test_database_connection

ENABLE_API_DOCS = os.getenv("ENABLE_API_DOCS", "false").strip().lower() in {
    "1", "true", "yes", "on"
}

app = FastAPI(
    title="Camp Operations Manager",
    description="Company-wide operational management platform",
    version="0.2.0",
    docs_url="/docs" if ENABLE_API_DOCS else None,
    redoc_url="/redoc" if ENABLE_API_DOCS else None,
    openapi_url="/openapi.json" if ENABLE_API_DOCS else None,
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(companies.router, prefix="/api/v1")
app.include_router(employees.router, prefix="/api/v1")
app.include_router(assignments.router, prefix="/api/v1")
app.include_router(attendance.router, prefix="/api/v1")
app.include_router(overtime.router, prefix="/api/v1")
app.include_router(organisation.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(roles.router, prefix="/api/v1")
app.include_router(membership_roles.router, prefix="/api/v1")
app.include_router(sync.router, prefix="/api/v1")
app.include_router(audit.router, prefix="/api/v1")
app.include_router(compensation.router, prefix="/api/v1")


@app.get("/health", tags=["System"])
async def health():
    return {
        "status": "healthy",
        "application": "Camp Operations Manager",
        "version": "0.2.0",
    }


@app.get("/health/database", tags=["System"])
def database_health():
    try:
        test_database_connection()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )

    return {
        "status": "healthy",
        "database": "connected",
    }


@app.get("/", tags=["System"])
async def root():
    return {
        "message": "Camp Operations Manager API",
        "documentation": "/docs" if ENABLE_API_DOCS else None,
        "api_version": "v1",
    }
