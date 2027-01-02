from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import Employee, MachineryMaintenanceEvent, MachineryMaintenanceLabourEntry
from app.request_context import get_client_ip
from app.schemas.machinery_maintenance_execution import (
    MaintenanceLabourEntryCreate,
    MaintenanceLabourEntryRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_on


router = APIRouter(
    prefix="/companies/{company_id}/machinery",
    tags=["Machinery Maintenance Labour"],
)


def _audit_labour_entry(db, auth, request, company_id, event, entry):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="machinery_maintenance_event.labour_recorded",
        entity_type="machinery_maintenance_event",
        entity_id=event.id,
        details={
            "labour_entry_id": str(entry.id),
            "employee_id": str(entry.employee_id),
            "worked_at": entry.worked_at.isoformat(),
            "minutes_spent": entry.minutes_spent,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.post(
    "/maintenance-events/{event_id}/labour-entries",
    response_model=MaintenanceLabourEntryRead,
    status_code=status.HTTP_201_CREATED,
)
def record_maintenance_labour(
    company_id: UUID,
    event_id: UUID,
    payload: MaintenanceLabourEntryCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = db.scalar(
        select(MachineryMaintenanceEvent)
        .where(
            MachineryMaintenanceEvent.id == event_id,
            MachineryMaintenanceEvent.company_id == company_id,
        )
        .with_for_update()
    )
    if event is None:
        raise HTTPException(404, "Maintenance event not found.")
    if event.status not in {"in_progress", "completed"} or event.started_at is None:
        raise HTTPException(409, "Labour can only be recorded against started maintenance.")
    if payload.worked_at < event.started_at:
        raise HTTPException(422, "Labour time cannot precede the maintenance start.")
    if event.performed_at is not None and payload.worked_at > event.performed_at:
        raise HTTPException(422, "Labour time cannot follow maintenance completion.")
    if payload.worked_at > datetime.now(timezone.utc):
        raise HTTPException(422, "Labour time cannot be in the future.")

    employee = db.scalar(
        select(Employee).where(
            Employee.id == payload.employee_id,
            Employee.company_id == company_id,
        ).with_for_update()
    )
    if employee is None:
        raise HTTPException(404, "Maintenance mechanic not found in this company.")
    require_employee_employment_on(
        db,
        employee,
        payload.worked_at.date(),
        detail="The maintenance mechanic must be employed on the recorded labour date.",
    )

    entry = MachineryMaintenanceLabourEntry(
        company_id=company_id,
        maintenance_event_id=event.id,
        employee_id=employee.id,
        recorded_by_user_id=auth.user.id,
        worked_at=payload.worked_at,
        minutes_spent=payload.minutes_spent,
        work_description=payload.work_description,
    )
    db.add(entry)
    try:
        db.flush()
        _audit_labour_entry(db, auth, request, company_id, event, entry)
        db.commit()
        db.refresh(entry)
        return entry
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Maintenance labour entry conflicts with company records.")


@router.get(
    "/maintenance-events/{event_id}/labour-entries",
    response_model=list[MaintenanceLabourEntryRead],
)
def list_maintenance_labour(
    company_id: UUID,
    event_id: UUID,
    employee_id: UUID | None = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    event = db.scalar(
        select(MachineryMaintenanceEvent).where(
            MachineryMaintenanceEvent.id == event_id,
            MachineryMaintenanceEvent.company_id == company_id,
        )
    )
    if event is None:
        raise HTTPException(404, "Maintenance event not found.")
    if limit < 1 or limit > 200 or offset < 0:
        raise HTTPException(422, "Limit must be between 1 and 200 and offset cannot be negative.")

    statement = select(MachineryMaintenanceLabourEntry).where(
        MachineryMaintenanceLabourEntry.company_id == company_id,
        MachineryMaintenanceLabourEntry.maintenance_event_id == event.id,
    )
    if employee_id is not None:
        statement = statement.where(MachineryMaintenanceLabourEntry.employee_id == employee_id)
    return db.scalars(
        statement.order_by(
            MachineryMaintenanceLabourEntry.worked_at.desc(),
            MachineryMaintenanceLabourEntry.id,
        ).offset(offset).limit(limit)
    ).all()
