import os

from fastapi import FastAPI, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api import (
    audit, auth, companies, employees, employment, assignments, attendance, overtime, membership_roles,
    organisation, reference_data, roles, users, sync, compensation, project_teams, project_lifecycle, project_locations, project_relationships, project_handovers, project_priority, project_decisions, operational_plans, operational_plan_structure, operational_tasks, operational_task_collaboration, operational_task_reporting, competency_catalogue, task_workforce_requirements, workforce_planning, employee_competency, employee_authorisations, employee_qualifications, employee_experience, training, inventory, documents, machinery, machinery_maintenance, machinery_maintenance_labour, machinery_maintenance_parts, machinery_workshop, safety_incidents, safety_emergency, safety_emergency_landing_zones, safety_emergency_evacuation_arrangements, safety_emergency_response_procedures, safety_emergency_instructions,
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
app.include_router(employment.router, prefix="/api/v1")
app.include_router(assignments.router, prefix="/api/v1")
app.include_router(attendance.router, prefix="/api/v1")
app.include_router(overtime.router, prefix="/api/v1")
app.include_router(organisation.router, prefix="/api/v1")
app.include_router(reference_data.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(project_teams.router, prefix="/api/v1")
app.include_router(project_handovers.router, prefix="/api/v1")
app.include_router(project_priority.router, prefix="/api/v1")
app.include_router(project_decisions.router, prefix="/api/v1")
app.include_router(operational_plans.router, prefix="/api/v1")
app.include_router(operational_plan_structure.router, prefix="/api/v1")
app.include_router(operational_tasks.router, prefix="/api/v1")
app.include_router(operational_task_collaboration.router, prefix="/api/v1")
app.include_router(operational_task_reporting.router, prefix="/api/v1")
app.include_router(competency_catalogue.competency_router, prefix="/api/v1")
app.include_router(competency_catalogue.authorisation_router, prefix="/api/v1")
app.include_router(task_workforce_requirements.router, prefix="/api/v1")
app.include_router(workforce_planning.router, prefix="/api/v1")
app.include_router(employee_competency.router, prefix="/api/v1")
app.include_router(employee_authorisations.router, prefix="/api/v1")
app.include_router(employee_qualifications.router, prefix="/api/v1")
app.include_router(employee_experience.router, prefix="/api/v1")
app.include_router(training.router, prefix="/api/v1")
app.include_router(project_lifecycle.router, prefix="/api/v1")
app.include_router(project_locations.company_router, prefix="/api/v1")
app.include_router(project_locations.project_router, prefix="/api/v1")
app.include_router(project_relationships.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(roles.router, prefix="/api/v1")
app.include_router(membership_roles.router, prefix="/api/v1")
app.include_router(sync.router, prefix="/api/v1")
app.include_router(audit.router, prefix="/api/v1")
app.include_router(compensation.router, prefix="/api/v1")
app.include_router(inventory.router, prefix="/api/v1")
app.include_router(machinery.router, prefix="/api/v1")
app.include_router(machinery_maintenance.router, prefix="/api/v1")
app.include_router(machinery_maintenance_labour.router, prefix="/api/v1")
app.include_router(machinery_maintenance_parts.router, prefix="/api/v1")
app.include_router(machinery_workshop.router, prefix="/api/v1")
app.include_router(safety_incidents.router, prefix="/api/v1")
app.include_router(safety_incidents.hazards_router, prefix="/api/v1")
app.include_router(safety_incidents.stop_work_router, prefix="/api/v1")
app.include_router(safety_incidents.operational_restrictions_router, prefix="/api/v1")
app.include_router(safety_emergency.router, prefix="/api/v1")
app.include_router(safety_emergency_landing_zones.router, prefix="/api/v1")
app.include_router(safety_emergency_evacuation_arrangements.router, prefix="/api/v1")
app.include_router(safety_emergency_response_procedures.router, prefix="/api/v1")
app.include_router(safety_emergency_instructions.router, prefix="/api/v1")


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
