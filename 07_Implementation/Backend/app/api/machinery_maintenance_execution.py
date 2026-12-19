from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import Employee, MachineryAsset, MachineryMaintenanceEvent, MachineryMaintenanceLabourEntry, MachineryMeterReading, MachineryType
from app.request_context import get_client_ip
from app.schemas.machinery_maintenance_execution import MaintenanceComplete, MaintenanceDefer, MaintenanceStart, MaintenanceLabourEntryCreate, MaintenanceLabourEntryRead
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event

router = APIRouter(prefix="/companies/{company_id}/machinery", tags=["Machinery Maintenance Execution"])


def _audit(db, auth, request, company_id, event, action, details):
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id, action=action,
        entity_type="machinery_maintenance_event", entity_id=event.id, details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


def _locked_event(db, company_id, event_id):
    event = db.scalar(select(MachineryMaintenanceEvent).where(
        MachineryMaintenanceEvent.id == event_id,
        MachineryMaintenanceEvent.company_id == company_id,
    ).with_for_update())
    if event is None:
        raise HTTPException(status_code=404, detail="Maintenance event not found.")
    return event


@router.post("/maintenance-events/{event_id}/start")
def start_maintenance_event(company_id: UUID, event_id: UUID, payload: MaintenanceStart,
                            request: Request, db: Session = Depends(get_db),
                            auth: CurrentAuth = Depends(get_current_auth)):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _locked_event(db, company_id, event_id)
    if event.status not in {"scheduled", "due", "overdue", "deferred"}:
        raise HTTPException(status_code=409, detail="This maintenance event cannot be started from its current status.")
    if event.started_at is not None:
        raise HTTPException(status_code=409, detail="Maintenance event already has a start timestamp.")
    event.status = "in_progress"
    event.started_at = payload.started_at
    event.deferred_until = None
    event.defer_reason = None
    _audit(db, auth, request, company_id, event, "machinery_maintenance_event.started",
           {"started_at": payload.started_at.isoformat()})
    db.commit()
    db.refresh(event)
    return event


@router.post("/maintenance-events/{event_id}/defer")
def defer_maintenance_event(company_id: UUID, event_id: UUID, payload: MaintenanceDefer,
                            request: Request, db: Session = Depends(get_db),
                            auth: CurrentAuth = Depends(get_current_auth)):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _locked_event(db, company_id, event_id)
    if event.status not in {"scheduled", "due", "overdue", "deferred"}:
        raise HTTPException(status_code=409, detail="Only unstarted maintenance can be deferred.")
    if payload.deferred_until <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Deferral time must be in the future.")
    event.status = "deferred"
    event.deferred_until = payload.deferred_until
    event.defer_reason = payload.defer_reason
    _audit(db, auth, request, company_id, event, "machinery_maintenance_event.deferred",
           {"deferred_until": payload.deferred_until.isoformat(), "reason": payload.defer_reason})
    db.commit()
    db.refresh(event)
    return event


@router.post("/maintenance-events/{event_id}/complete")
def complete_maintenance_event(company_id: UUID, event_id: UUID, payload: MaintenanceComplete,
                               request: Request, db: Session = Depends(get_db),
                               auth: CurrentAuth = Depends(get_current_auth)):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _locked_event(db, company_id, event_id)
    if event.status != "in_progress" or event.started_at is None:
        raise HTTPException(status_code=409, detail="Only an in-progress maintenance event can be completed.")
    if payload.performed_at < event.started_at:
        raise HTTPException(status_code=422, detail="Completion cannot precede the maintenance start.")
    employee = db.scalar(select(Employee).where(
        Employee.id == payload.performed_by_employee_id,
        Employee.company_id == company_id,
    ))
    if employee is None:
        raise HTTPException(status_code=404, detail="Maintenance performer not found in this company.")
    asset = db.scalar(select(MachineryAsset).where(
        MachineryAsset.id == event.machinery_asset_id,
        MachineryAsset.company_id == company_id,
    ))
    machinery_type = db.scalar(select(MachineryType).where(
        MachineryType.id == asset.machinery_type_id,
        MachineryType.company_id == company_id,
    ))
    if payload.performed_meter_value is not None:
        if event.due_meter_type not in {"hour_meter", "odometer"}:
            raise HTTPException(status_code=409, detail="A compatible due meter type is required to record a completion meter.")
        expected_type = "hour_meter" if machinery_type.meter_type == "hour_meter" else "odometer"
        if event.due_meter_type != expected_type:
            raise HTTPException(status_code=409, detail="Completion meter type does not match the machinery type.")
        previous = db.scalar(select(MachineryMeterReading).where(
            MachineryMeterReading.company_id == company_id,
            MachineryMeterReading.machinery_asset_id == asset.id,
            MachineryMeterReading.meter_type == event.due_meter_type,
        ).order_by(MachineryMeterReading.reading_at.desc(), MachineryMeterReading.id.desc()).limit(1))
        if previous is not None and payload.performed_meter_value < previous.reading_value:
            raise HTTPException(status_code=409, detail="Meter reading cannot be lower than the latest recorded reading.")
        db.add(MachineryMeterReading(
            company_id=company_id, machinery_asset_id=asset.id,
            meter_type=event.due_meter_type, reading_value=payload.performed_meter_value,
            unit="hours" if event.due_meter_type == "hour_meter" else "km",
            reading_at=payload.performed_at, source="service_report",
            recorded_by_user_id=auth.user.id, notes=payload.notes,
        ))
    event.status = "completed"
    event.performed_at = payload.performed_at
    event.performed_by_employee_id = payload.performed_by_employee_id
    event.performed_meter_value = payload.performed_meter_value
    event.next_due_at = payload.next_due_at
    event.next_due_meter_value = payload.next_due_meter_value
    event.maintenance_reference = payload.maintenance_reference
    if payload.notes is not None:
        event.notes = payload.notes
    _audit(db, auth, request, company_id, event, "machinery_maintenance_event.completed", {
        "performed_at": payload.performed_at.isoformat(),
        "performed_by_employee_id": str(payload.performed_by_employee_id),
        "performed_meter_value": str(payload.performed_meter_value) if payload.performed_meter_value is not None else None,
        "next_due_at": payload.next_due_at.isoformat() if payload.next_due_at else None,
        "next_due_meter_value": str(payload.next_due_meter_value) if payload.next_due_meter_value is not None else None,
    })
    try:
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Maintenance completion conflicts with existing records.")


@router.post("/maintenance-events/{event_id}/cancel")
def cancel_maintenance_event(company_id: UUID, event_id: UUID, request: Request,
                             db: Session = Depends(get_db),
                             auth: CurrentAuth = Depends(get_current_auth)):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _locked_event(db, company_id, event_id)
    if event.status in {"completed", "cancelled", "in_progress"}:
        raise HTTPException(status_code=409, detail="This maintenance event cannot be cancelled from its current status.")
    event.status = "cancelled"
    _audit(db, auth, request, company_id, event, "machinery_maintenance_event.cancelled", {})
    db.commit()
    db.refresh(event)
    return event


@router.get("/assets/{asset_id}/meter-readings")
def list_meter_readings(company_id: UUID, asset_id: UUID, limit: int = 100,
                         db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth)):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset = db.scalar(select(MachineryAsset).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id))
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 200.")
    return db.scalars(select(MachineryMeterReading).where(
        MachineryMeterReading.company_id == company_id,
        MachineryMeterReading.machinery_asset_id == asset_id,
    ).order_by(MachineryMeterReading.reading_at.desc(), MachineryMeterReading.id.desc()).limit(limit)).all()


@router.post(
    "/maintenance-events/{event_id}/labour-entries",
    response_model=MaintenanceLabourEntryRead,
    status_code=status.HTTP_201_CREATED,
)
def record_maintenance_labour(
    company_id: UUID, event_id: UUID, payload: MaintenanceLabourEntryCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _locked_event(db, company_id, event_id)
    if event.status not in {"in_progress", "completed"} or event.started_at is None:
        raise HTTPException(409, "Labour can only be recorded against started maintenance.")
    if payload.worked_at < event.started_at:
        raise HTTPException(422, "Labour time cannot precede the maintenance start.")
    if event.performed_at is not None and payload.worked_at > event.performed_at:
        raise HTTPException(422, "Labour time cannot follow maintenance completion.")
    if payload.worked_at > datetime.now(timezone.utc):
        raise HTTPException(422, "Labour time cannot be in the future.")
    employee = db.scalar(select(Employee).where(
        Employee.id == payload.employee_id,
        Employee.company_id == company_id,
    ))
    if employee is None:
        raise HTTPException(404, "Maintenance mechanic not found in this company.")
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
        _audit(db, auth, request, company_id, event, "machinery_maintenance_event.labour_recorded", {
            "labour_entry_id": str(entry.id),
            "employee_id": str(employee.id),
            "worked_at": payload.worked_at.isoformat(),
            "minutes_spent": payload.minutes_spent,
        })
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
    company_id: UUID, event_id: UUID, employee_id: UUID | None = None,
    limit: int = 100, offset: int = 0,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    event = db.scalar(select(MachineryMaintenanceEvent).where(
        MachineryMaintenanceEvent.id == event_id,
        MachineryMaintenanceEvent.company_id == company_id,
    ))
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
