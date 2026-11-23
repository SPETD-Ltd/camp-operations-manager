from fastapi import FastAPI, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api import companies, employees
from app.database import test_database_connection

app = FastAPI(
    title="Camp Operations Manager",
    description="Company-wide operational management platform",
    version="0.2.0",
)

app.include_router(companies.router, prefix="/api/v1")
app.include_router(employees.router, prefix="/api/v1")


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
        user, database = test_database_connection()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )

    return {
        "status": "healthy",
        "database": "connected",
        "user": user,
        "database_name": database,
    }


@app.get("/", tags=["System"])
async def root():
    return {
        "message": "Camp Operations Manager API",
        "documentation": "/docs",
        "api_version": "v1",
    }
