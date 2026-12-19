from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    Employee,
    MachineryAsset,
    MachineryMaintenanceEvent,
    MachineryMaintenanceFinding,
    MachineryMaintenanceFindingDefectLink,
    MachineryDefect,
    MachineryMaintenancePlan,
    MachineryMeterReading,
    MachineryMeterReadingCorrection,
    MachineryType,
)
from app.request_context import get_client_ip
from app.schemas.machinery_maintenance import (
    MachineryMaintenanceEventCreate,
    MachineryMaintenanceEventRead,
    MachineryMaintenancePlanCreate,
    MachineryMaintenancePlanActivate,
    MachineryMaintenancePlanRead,
    MachineryMaintenancePlanRetire,
    MachineryMaintenancePlanGenerationRead,
    MachineryMeterReadingCreate,
    MachineryMeterReadingRead,
    MachineryMaintenanceDefer,
    MachineryMaintenanceComplete,
    MachineryMaintenanceCancel,
    MachineryMaintenanceStart,
    MachineryMaintenanceFindingCreate,
    MachineryMaintenanceFindingRead,
    MachineryMaintenanceFindingDefectLinkCreate,
    MachineryMaintenanceFindingDefectLinkRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event


router = APIRouter(
    prefix="/companies/{company_id}/machinery",
    tags=["Machinery Preventive Maintenance"],
)


def _audit(db, auth, request, company_id, entity_type, entity_id, action, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("/maintenance-plans", response_model=list[MachineryMaintenancePlanRead])
def list_maintenance_plans(
    company_id: UUID,
    machinery_type_id: UUID | None = None,
    machinery_asset_id: UUID | None = None,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    statement = select(MachineryMaintenancePlan).where(
        MachineryMaintenancePlan.company_id == company_id
    )
    if machinery_type_id is not None:
        statement = statement.where(MachineryMaintenancePlan.machinery_type_id == machinery_type_id)
    if machinery_asset_id is not None:
        statement = statement.where(MachineryMaintenancePlan.machinery_asset_id == machinery_asset_id)
    if not include_inactive:
        statement = statement.where(MachineryMaintenancePlan.is_active.is_(True))
    return db.scalars(
        statement.order_by(MachineryMaintenancePlan.plan_code, MachineryMaintenancePlan.id)
    ).all()


@router.post(
    "/maintenance-plans",
    response_model=MachineryMaintenancePlanRead,
    status_code=status.HTTP_201_CREATED,
)
def create_maintenance_plan(
    company_id: UUID,
    payload: MachineryMaintenancePlanCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    if payload.machinery_type_id is not None:
        target = db.scalar(
            select(MachineryType).where(
                MachineryType.id == payload.machinery_type_id,
                MachineryType.company_id == company_id,
                MachineryType.is_active.is_(True),
            )
        )
        if target is None:
            raise HTTPException(status_code=404, detail="Active machinery type not found.")
    else:
        target = db.scalar(
            select(MachineryAsset).where(
                MachineryAsset.id == payload.machinery_asset_id,
                MachineryAsset.company_id == company_id,
                MachineryAsset.lifecycle_status == "active",
            )
        )
        if target is None:
            raise HTTPException(status_code=404, detail="Active machinery asset not found.")
    plan = MachineryMaintenancePlan(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        is_active=False,
        **payload.model_dump(),
    )
    db.add(plan)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_maintenance_plan", plan.id,
            "machinery_maintenance_plan.created",
            {
                "plan_code": plan.plan_code,
                "maintenance_type": plan.maintenance_type,
                "interval_type": plan.interval_type,
                "interval_value": str(plan.interval_value),
                "machinery_type_id": str(plan.machinery_type_id) if plan.machinery_type_id else None,
                "machinery_asset_id": str(plan.machinery_asset_id) if plan.machinery_asset_id else None,
            },
        )
        db.commit()
        db.refresh(plan)
        return plan
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A maintenance plan with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/maintenance-plans/{plan_id}/activate",
    response_model=MachineryMaintenancePlanRead,
)
def activate_maintenance_plan(
    company_id: UUID,
    plan_id: UUID,
    payload: MachineryMaintenancePlanActivate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    plan = db.scalar(
        select(MachineryMaintenancePlan)
        .where(
            MachineryMaintenancePlan.id == plan_id,
            MachineryMaintenancePlan.company_id == company_id,
        )
        .with_for_update()
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Maintenance plan not found.")
    if plan.is_active:
        raise HTTPException(status_code=409, detail="Maintenance plan is already active.")
    if plan.effective_end_date is not None:
        raise HTTPException(status_code=409, detail="A retired maintenance plan cannot be activated.")

    if plan.machinery_type_id is not None:
        target_active = db.scalar(
            select(MachineryType.id).where(
                MachineryType.id == plan.machinery_type_id,
                MachineryType.company_id == company_id,
                MachineryType.is_active.is_(True),
            )
        )
    else:
        target_active = db.scalar(
            select(MachineryAsset.id).where(
                MachineryAsset.id == plan.machinery_asset_id,
                MachineryAsset.company_id == company_id,
                MachineryAsset.lifecycle_status == "active",
            )
        )
    if target_active is None:
        raise HTTPException(
            status_code=409,
            detail="The maintenance plan target is no longer active.",
        )

    plan.is_active = True
    _audit(
        db, auth, request, company_id, "machinery_maintenance_plan", plan.id,
        "machinery_maintenance_plan.activated",
        {
            "plan_code": plan.plan_code,
            "effective_start_date": plan.effective_start_date.isoformat(),
            "reason": payload.reason,
        },
    )
    try:
        db.commit()
        db.refresh(plan)
        return plan
    except Exception:
        db.rollback()
        raise


@router.post(
    "/maintenance-plans/{plan_id}/retire",
    response_model=MachineryMaintenancePlanRead,
)
def retire_maintenance_plan(
    company_id: UUID,
    plan_id: UUID,
    payload: MachineryMaintenancePlanRetire,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    plan = db.scalar(
        select(MachineryMaintenancePlan)
        .where(
            MachineryMaintenancePlan.id == plan_id,
            MachineryMaintenancePlan.company_id == company_id,
        )
        .with_for_update()
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Maintenance plan not found.")
    if not plan.is_active and plan.effective_end_date is not None:
        raise HTTPException(status_code=409, detail="Maintenance plan is already retired.")
    if payload.effective_end_date < plan.effective_start_date:
        raise HTTPException(
            status_code=422,
            detail="Retirement date cannot precede the maintenance plan start date.",
        )
    if payload.effective_end_date > date.today():
        raise HTTPException(
            status_code=422,
            detail="A maintenance plan can only be retired on or before today.",
        )
    plan.effective_end_date = payload.effective_end_date
    plan.is_active = False
    _audit(
        db, auth, request, company_id, "machinery_maintenance_plan", plan.id,
        "machinery_maintenance_plan.retired",
        {
            "effective_end_date": payload.effective_end_date.isoformat(),
            "reason": payload.reason,
        },
    )
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/maintenance-events", response_model=list[MachineryMaintenanceEventRead])
def list_maintenance_events(
    company_id: UUID,
    machinery_asset_id: UUID | None = None,
    event_status: str | None = Query(
        default=None,
        pattern="^(scheduled|due|overdue|in_progress|completed|deferred|cancelled)$",
    ),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    statement = select(MachineryMaintenanceEvent).where(
        MachineryMaintenanceEvent.company_id == company_id
    )
    if machinery_asset_id is not None:
        statement = statement.where(MachineryMaintenanceEvent.machinery_asset_id == machinery_asset_id)
    events = db.scalars(
        statement.order_by(
            MachineryMaintenanceEvent.due_at.is_(None),
            MachineryMaintenanceEvent.due_at,
            MachineryMaintenanceEvent.id,
        ).offset(offset).limit(limit)
    ).all()
    projected = []
    now = datetime.now(timezone.utc)
    for event in events:
        if event.status in ("scheduled", "due", "overdue", "deferred"):
            if event.status == "deferred" and event.deferred_until and event.deferred_until > now:
                projected_status = "deferred"
            else:
                calendar_overdue = event.due_at is not None and event.due_at < now
                calendar_due = event.due_at is not None and event.due_at <= now
                meter_value = None
                if event.due_meter_type is not None:
                    readings = db.scalars(
                        select(MachineryMeterReading).where(
                            MachineryMeterReading.company_id == company_id,
                            MachineryMeterReading.machinery_asset_id == event.machinery_asset_id,
                            MachineryMeterReading.meter_type == event.due_meter_type,
                        ).order_by(
                            MachineryMeterReading.reading_at.desc(),
                            MachineryMeterReading.created_at.desc(),
                            MachineryMeterReading.id.desc(),
                        )
                    ).all()
                    corrections = {}
                    if readings:
                        correction_rows = db.scalars(
                            select(MachineryMeterReadingCorrection).where(
                                MachineryMeterReadingCorrection.company_id == company_id,
                                MachineryMeterReadingCorrection.original_reading_id.in_(
                                    [reading.id for reading in readings]
                                ),
                            )
                        ).all()
                        corrections = {
                            correction.original_reading_id: correction
                            for correction in correction_rows
                        }
                    meter_value = None
                    for reading in readings:
                        correction = corrections.get(reading.id)
                        if correction is not None and correction.action == "voided":
                            continue
                        meter_value = (
                            correction.corrected_value
                            if correction is not None
                            else reading.reading_value
                        )
                        break
                meter_overdue = (
                    meter_value is not None and event.due_meter_value is not None
                    and meter_value > event.due_meter_value
                )
                meter_due = (
                    meter_value is not None and event.due_meter_value is not None
                    and meter_value >= event.due_meter_value
                )
                if calendar_overdue or meter_overdue:
                    projected_status = "overdue"
                elif calendar_due or meter_due:
                    projected_status = "due"
                else:
                    projected_status = "scheduled"
            event.status = projected_status
        if event_status is None or event.status == event_status:
            projected.append(event)
    return projected



@router.post(
    "/maintenance-plans/generate-events",
    response_model=MachineryMaintenancePlanGenerationRead,
)
def generate_maintenance_events_from_plans(
    company_id: UUID,
    request: Request,
    as_of_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Create at most one open maintenance event per active plan/asset pair."""
    require_company_permission(db, auth, company_id, "machinery.manage")
    effective_date = as_of_date or datetime.now(timezone.utc).date()
    plans = db.scalars(
        select(MachineryMaintenancePlan).where(
            MachineryMaintenancePlan.company_id == company_id,
            MachineryMaintenancePlan.is_active.is_(True),
            MachineryMaintenancePlan.effective_start_date <= effective_date,
            (MachineryMaintenancePlan.effective_end_date.is_(None))
            | (MachineryMaintenancePlan.effective_end_date >= effective_date),
        ).order_by(MachineryMaintenancePlan.id).with_for_update()
    ).all()
    results = []
    pending_statuses = ("scheduled", "due", "overdue", "in_progress", "deferred")

    for plan in plans:
        if plan.machinery_asset_id is not None:
            assets = db.scalars(select(MachineryAsset).where(
                MachineryAsset.id == plan.machinery_asset_id,
                MachineryAsset.company_id == company_id,
                MachineryAsset.lifecycle_status == "active",
            ).with_for_update()).all()
        else:
            assets = db.scalars(select(MachineryAsset).where(
                MachineryAsset.company_id == company_id,
                MachineryAsset.machinery_type_id == plan.machinery_type_id,
                MachineryAsset.lifecycle_status == "active",
            ).order_by(MachineryAsset.id).with_for_update()).all()

        for asset in assets:
            pending = db.scalar(select(MachineryMaintenanceEvent.id).where(
                MachineryMaintenanceEvent.company_id == company_id,
                MachineryMaintenanceEvent.machinery_asset_id == asset.id,
                MachineryMaintenanceEvent.maintenance_plan_id == plan.id,
                MachineryMaintenanceEvent.status.in_(pending_statuses),
            ).with_for_update())
            if pending is not None:
                results.append({
                    "plan_id": plan.id, "machinery_asset_id": asset.id,
                    "outcome": "skipped", "reason": "An open maintenance event already exists for this plan and asset.",
                })
                continue

            completed = db.scalar(select(MachineryMaintenanceEvent).where(
                MachineryMaintenanceEvent.company_id == company_id,
                MachineryMaintenanceEvent.machinery_asset_id == asset.id,
                MachineryMaintenanceEvent.maintenance_plan_id == plan.id,
                MachineryMaintenanceEvent.status == "completed",
            ).order_by(
                MachineryMaintenanceEvent.performed_at.desc(),
                MachineryMaintenanceEvent.created_at.desc(),
            ).limit(1))
            due_at = None
            due_meter_type = None
            due_meter_value = None
            reason = None

            if plan.interval_type == "calendar_days":
                interval_days = int(plan.interval_value)
                if completed is not None:
                    due_at = completed.next_due_at or (
                        completed.performed_at + timedelta(days=interval_days)
                        if completed.performed_at is not None else None
                    )
                else:
                    first_due = plan.effective_start_date + timedelta(days=interval_days)
                    due_at = datetime.combine(first_due, datetime.min.time(), tzinfo=timezone.utc)
                if due_at is None:
                    reason = "The last completed event has no completion timestamp for the next calendar interval."
            else:
                expected_meter_type = "hour_meter" if plan.interval_type == "operating_hours" else "odometer"
                due_meter_type = expected_meter_type
                machinery_type = db.scalar(select(MachineryType).where(
                    MachineryType.id == asset.machinery_type_id,
                    MachineryType.company_id == company_id,
                ))
                if machinery_type is None or machinery_type.meter_type != expected_meter_type:
                    reason = "The plan interval does not match the asset's configured meter type."
                elif completed is not None:
                    if completed.next_due_meter_value is not None:
                        due_meter_value = completed.next_due_meter_value
                    elif completed.performed_meter_value is not None:
                        due_meter_value = completed.performed_meter_value + plan.interval_value
                    else:
                        reason = "The last completed event has no meter reading for the next interval."
                else:
                    readings = db.scalars(select(MachineryMeterReading).where(
                        MachineryMeterReading.company_id == company_id,
                        MachineryMeterReading.machinery_asset_id == asset.id,
                        MachineryMeterReading.meter_type == expected_meter_type,
                    ).order_by(
                        MachineryMeterReading.reading_at.desc(),
                        MachineryMeterReading.id.desc(),
                    )).all()
                    corrections = {}
                    if readings:
                        correction_rows = db.scalars(select(MachineryMeterReadingCorrection).where(
                            MachineryMeterReadingCorrection.company_id == company_id,
                            MachineryMeterReadingCorrection.original_reading_id.in_([row.id for row in readings]),
                        )).all()
                        corrections = {row.original_reading_id: row for row in correction_rows}
                    effective_reading = None
                    for reading in readings:
                        correction = corrections.get(reading.id)
                        if correction is not None and correction.action == "voided":
                            continue
                        effective_reading = (
                            correction.corrected_value if correction is not None else reading.reading_value
                        )
                        break
                    if effective_reading is None:
                        reason = "No effective meter reading is available to establish the first maintenance interval."
                    else:
                        due_meter_value = effective_reading + plan.interval_value

            if reason is None and plan.effective_end_date is not None:
                due_date = due_at.date() if due_at is not None else effective_date
                if due_date > plan.effective_end_date:
                    reason = "The calculated next due date falls after the plan's effective end date."

            if reason is not None:
                results.append({
                    "plan_id": plan.id, "machinery_asset_id": asset.id,
                    "outcome": "skipped", "reason": reason,
                })
                continue

            event = MachineryMaintenanceEvent(
                company_id=company_id,
                machinery_asset_id=asset.id,
                maintenance_plan_id=plan.id,
                status="scheduled",
                due_at=due_at,
                due_meter_type=due_meter_type,
                due_meter_value=due_meter_value,
                created_by_user_id=auth.user.id,
                notes=f"Generated from maintenance plan {plan.plan_code}.",
            )
            db.add(event)
            db.flush()
            _audit(
                db, auth, request, company_id, "machinery_maintenance_event", event.id,
                "machinery_maintenance_event.generated_from_plan",
                {
                    "maintenance_plan_id": str(plan.id),
                    "machinery_asset_id": str(asset.id),
                    "due_at": due_at.isoformat() if due_at else None,
                    "due_meter_type": due_meter_type,
                    "due_meter_value": str(due_meter_value) if due_meter_value is not None else None,
                },
            )
            results.append({
                "plan_id": plan.id, "machinery_asset_id": asset.id,
                "outcome": "created", "event_id": event.id,
                "due_at": due_at, "due_meter_type": due_meter_type,
                "due_meter_value": due_meter_value,
            })

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Maintenance event generation conflicted with another operation.")
    return {
        "as_of_date": effective_date,
        "generated_count": sum(1 for item in results if item["outcome"] == "created"),
        "skipped_count": sum(1 for item in results if item["outcome"] == "skipped"),
        "results": results,
    }


@router.post(
    "/assets/{asset_id}/maintenance-events",
    response_model=MachineryMaintenanceEventRead,
    status_code=status.HTTP_201_CREATED,
)
def schedule_maintenance_event(
    company_id: UUID,
    asset_id: UUID,
    payload: MachineryMaintenanceEventCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset = db.scalar(
        select(MachineryAsset).where(
            MachineryAsset.id == asset_id,
            MachineryAsset.company_id == company_id,
            MachineryAsset.lifecycle_status == "active",
        )
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Active machinery asset not found.")
    machinery_type = db.scalar(
        select(MachineryType).where(
            MachineryType.id == asset.machinery_type_id,
            MachineryType.company_id == company_id,
        )
    )
    plan = None
    if payload.maintenance_plan_id is not None:
        plan = db.scalar(
            select(MachineryMaintenancePlan).where(
                MachineryMaintenancePlan.id == payload.maintenance_plan_id,
                MachineryMaintenancePlan.company_id == company_id,
                MachineryMaintenancePlan.is_active.is_(True),
            )
        )
        if plan is None:
            raise HTTPException(status_code=404, detail="Active maintenance plan not found.")
        if plan.machinery_asset_id is not None and plan.machinery_asset_id != asset.id:
            raise HTTPException(status_code=409, detail="Maintenance plan belongs to another asset.")
        if plan.machinery_type_id is not None and plan.machinery_type_id != asset.machinery_type_id:
            raise HTTPException(status_code=409, detail="Maintenance plan does not apply to this asset type.")
        today = date.today()
        if today < plan.effective_start_date or (
            plan.effective_end_date is not None and today > plan.effective_end_date
        ):
            raise HTTPException(status_code=409, detail="Maintenance plan is outside its effective dates.")
    if payload.due_meter_type is not None:
        if machinery_type.meter_type != payload.due_meter_type:
            raise HTTPException(status_code=409, detail="Meter type does not match the machinery type.")
    event = MachineryMaintenanceEvent(
        company_id=company_id,
        machinery_asset_id=asset_id,
        created_by_user_id=auth.user.id,
        status="scheduled",
        **payload.model_dump(),
    )
    db.add(event)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_maintenance_event", event.id,
            "machinery_maintenance_event.scheduled",
            {
                "machinery_asset_id": str(asset_id),
                "maintenance_plan_id": str(plan.id) if plan else None,
                "due_at": payload.due_at.isoformat() if payload.due_at else None,
                "due_meter_type": payload.due_meter_type,
                "due_meter_value": str(payload.due_meter_value) if payload.due_meter_value is not None else None,
            },
        )
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Maintenance event conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise



def _get_event(db: Session, company_id: UUID, event_id: UUID):
    event = db.scalar(
        select(MachineryMaintenanceEvent).where(
            MachineryMaintenanceEvent.id == event_id,
            MachineryMaintenanceEvent.company_id == company_id,
        ).with_for_update()
    )
    if event is None:
        raise HTTPException(status_code=404, detail="Maintenance event not found.")
    return event


def _audit_execution(db, auth, request, company_id, event, action, details):
    _audit(
        db, auth, request, company_id, "machinery_maintenance_event",
        event.id, action, details,
    )


@router.post(
    "/assets/{asset_id}/meter-readings",
    response_model=MachineryMeterReadingRead,
    status_code=status.HTTP_201_CREATED,
)
def record_meter_reading(
    company_id: UUID,
    asset_id: UUID,
    payload: MachineryMeterReadingCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset = db.scalar(select(MachineryAsset).where(
        MachineryAsset.id == asset_id,
        MachineryAsset.company_id == company_id,
    ))
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    machinery_type = db.scalar(select(MachineryType).where(
        MachineryType.id == asset.machinery_type_id,
        MachineryType.company_id == company_id,
    ))
    if machinery_type.meter_type != payload.meter_type:
        raise HTTPException(status_code=409, detail="Meter type does not match this machinery type.")
    latest = db.scalar(
        select(MachineryMeterReading).where(
            MachineryMeterReading.company_id == company_id,
            MachineryMeterReading.machinery_asset_id == asset_id,
            MachineryMeterReading.meter_type == payload.meter_type,
        ).order_by(MachineryMeterReading.reading_at.desc(), MachineryMeterReading.created_at.desc()).limit(1)
    )
    if latest is not None and payload.reading_value < latest.reading_value:
        raise HTTPException(status_code=409, detail="Meter reading cannot be lower than the latest recorded value.")
    if latest is not None and payload.reading_at < latest.reading_at:
        raise HTTPException(status_code=409, detail="Meter reading timestamp cannot precede the latest reading.")
    reading = MachineryMeterReading(
        company_id=company_id,
        machinery_asset_id=asset_id,
        meter_type=payload.meter_type,
        reading_value=payload.reading_value,
        unit="hours" if payload.meter_type == "hour_meter" else "km",
        reading_at=payload.reading_at,
        source=payload.source,
        recorded_by_user_id=auth.user.id,
        notes=payload.notes,
    )
    db.add(reading)
    try:
        db.flush()
        _audit(db, auth, request, company_id, "machinery_meter_reading", reading.id,
            "machinery_meter_reading.recorded", {
                "asset_id": str(asset_id), "meter_type": reading.meter_type,
                "reading_value": str(reading.reading_value), "reading_at": reading.reading_at.isoformat(),
                "source": reading.source,
            })
        db.commit()
        db.refresh(reading)
        return reading
    except Exception:
        db.rollback()
        raise


@router.get(
    "/assets/{asset_id}/meter-readings",
    response_model=list[MachineryMeterReadingRead],
)
def list_meter_readings(
    company_id: UUID,
    asset_id: UUID,
    meter_type: str | None = Query(default=None, pattern="^(hour_meter|odometer)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset_exists = db.scalar(select(MachineryAsset.id).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ))
    if asset_exists is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    statement = select(MachineryMeterReading).where(
        MachineryMeterReading.company_id == company_id,
        MachineryMeterReading.machinery_asset_id == asset_id,
    )
    if meter_type:
        statement = statement.where(MachineryMeterReading.meter_type == meter_type)
    return db.scalars(statement.order_by(
        MachineryMeterReading.reading_at.desc(),
        MachineryMeterReading.created_at.desc(),
    ).offset(offset).limit(limit)).all()


@router.post("/maintenance-events/{event_id}/start", response_model=MachineryMaintenanceEventRead)
def start_maintenance_event(
    company_id: UUID, event_id: UUID, payload: MachineryMaintenanceStart, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _get_event(db, company_id, event_id)
    if event.status not in ("scheduled", "due", "overdue", "deferred"):
        raise HTTPException(status_code=409, detail="Only scheduled, due, overdue or deferred work can be started.")
    event.status = "in_progress"
    event.started_at = payload.started_at or datetime.now(timezone.utc)
    event.deferred_until = None
    event.defer_reason = None
    _audit_execution(db, auth, request, company_id, event, "machinery_maintenance_event.started", {"started_at": event.started_at.isoformat()})
    db.commit()
    db.refresh(event)
    return event


@router.post("/maintenance-events/{event_id}/defer", response_model=MachineryMaintenanceEventRead)
def defer_maintenance_event(
    company_id: UUID, event_id: UUID, payload: MachineryMaintenanceDefer, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _get_event(db, company_id, event_id)
    if event.status not in ("scheduled", "due", "overdue", "deferred"):
        raise HTTPException(status_code=409, detail="Only unstarted maintenance can be deferred.")
    if payload.deferred_until <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Deferral must be in the future.")
    event.status = "deferred"
    event.deferred_until = payload.deferred_until
    event.defer_reason = payload.defer_reason
    _audit_execution(db, auth, request, company_id, event, "machinery_maintenance_event.deferred",
        {"deferred_until": payload.deferred_until.isoformat(), "reason": payload.defer_reason})
    db.commit()
    db.refresh(event)
    return event


@router.post("/maintenance-events/{event_id}/complete", response_model=MachineryMaintenanceEventRead)
def complete_maintenance_event(
    company_id: UUID, event_id: UUID, payload: MachineryMaintenanceComplete, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _get_event(db, company_id, event_id)
    if event.status != "in_progress":
        raise HTTPException(status_code=409, detail="Only work in progress can be completed.")
    if event.started_at and payload.performed_at < event.started_at:
        raise HTTPException(status_code=422, detail="Completion cannot precede the start time.")
    employee = db.scalar(select(Employee).where(
        Employee.id == payload.performed_by_employee_id,
        Employee.company_id == company_id,
        Employee.is_active.is_(True),
    ))
    if employee is None:
        raise HTTPException(status_code=404, detail="Active performing employee not found.")
    asset = db.scalar(select(MachineryAsset).where(
        MachineryAsset.id == event.machinery_asset_id,
        MachineryAsset.company_id == company_id,
    ))
    machinery_type = db.scalar(select(MachineryType).where(
        MachineryType.id == asset.machinery_type_id,
        MachineryType.company_id == company_id,
    ))
    if payload.performed_meter_value is not None:
        if event.due_meter_type is None or machinery_type.meter_type != event.due_meter_type:
            raise HTTPException(status_code=409, detail="Completion meter type is not compatible with this event.")
        latest = db.scalar(select(MachineryMeterReading).where(
            MachineryMeterReading.company_id == company_id,
            MachineryMeterReading.machinery_asset_id == asset.id,
            MachineryMeterReading.meter_type == event.due_meter_type,
        ).order_by(MachineryMeterReading.reading_at.desc(), MachineryMeterReading.created_at.desc()).limit(1))
        if latest and payload.performed_meter_value < latest.reading_value:
            raise HTTPException(status_code=409, detail="Completion meter reading cannot be lower than the latest reading.")
        if latest and payload.performed_at < latest.reading_at:
            raise HTTPException(status_code=409, detail="Completion timestamp cannot precede the latest meter reading.")
        reading = MachineryMeterReading(
            company_id=company_id, machinery_asset_id=asset.id,
            meter_type=event.due_meter_type, reading_value=payload.performed_meter_value,
            unit="hours" if event.due_meter_type == "hour_meter" else "km",
            reading_at=payload.performed_at, source="service_report",
            recorded_by_user_id=auth.user.id, notes="Recorded at maintenance completion",
        )
        db.add(reading)
    elif payload.next_due_meter_value is not None:
        raise HTTPException(status_code=422, detail="A completion meter reading is required for the next meter threshold.")
    event.status = "completed"
    event.performed_at = payload.performed_at
    event.performed_by_employee_id = employee.id
    event.performed_meter_value = payload.performed_meter_value
    event.next_due_at = payload.next_due_at
    event.next_due_meter_value = payload.next_due_meter_value
    event.maintenance_reference = payload.maintenance_reference.strip() if payload.maintenance_reference else None
    if payload.notes:
        event.notes = payload.notes.strip() or None
    _audit_execution(db, auth, request, company_id, event, "machinery_maintenance_event.completed", {
        "performed_at": payload.performed_at.isoformat(),
        "performed_by_employee_id": str(employee.id),
        "performed_meter_value": str(payload.performed_meter_value) if payload.performed_meter_value is not None else None,
        "next_due_at": payload.next_due_at.isoformat() if payload.next_due_at else None,
        "next_due_meter_value": str(payload.next_due_meter_value) if payload.next_due_meter_value is not None else None,
    })
    db.commit()
    db.refresh(event)
    return event


@router.post("/maintenance-events/{event_id}/cancel", response_model=MachineryMaintenanceEventRead)
def cancel_maintenance_event(
    company_id: UUID, event_id: UUID, request: Request, payload: MachineryMaintenanceCancel | None = None,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _get_event(db, company_id, event_id)
    if event.status in ("in_progress", "completed", "cancelled"):
        raise HTTPException(status_code=409, detail="Completed or cancelled maintenance cannot be cancelled.")
    if payload is None:
        raise HTTPException(status_code=422, detail="A cancellation reason is required.")
    previous_status = event.status
    event.status = "cancelled"
    _audit_execution(db, auth, request, company_id, event, "machinery_maintenance_event.cancelled",
        {"previous_status": previous_status, "reason": payload.reason})
    db.commit()
    db.refresh(event)
    return event


@router.post("/maintenance-events/{event_id}/findings", response_model=MachineryMaintenanceFindingRead, status_code=status.HTTP_201_CREATED)
def create_maintenance_finding(
    company_id: UUID, event_id: UUID, payload: MachineryMaintenanceFindingCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    event = _get_event(db, company_id, event_id)
    if event.status != "completed":
        raise HTTPException(status_code=409, detail="Findings can only be recorded against completed maintenance.")
    finding = MachineryMaintenanceFinding(
        company_id=company_id, maintenance_event_id=event.id,
        finding_type=payload.finding_type, title=payload.title, description=payload.description,
        recorded_by_user_id=auth.user.id,
    )
    db.add(finding)
    try:
        db.flush()
        _audit_execution(db, auth, request, company_id, event, "machinery_maintenance_event.finding_recorded", {
            "finding_id": str(finding.id), "finding_type": finding.finding_type, "title": finding.title,
        })
        db.commit()
        db.refresh(finding)
        return finding
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Maintenance finding conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise


@router.get("/maintenance-events/{event_id}/findings", response_model=list[MachineryMaintenanceFindingRead])
def list_maintenance_findings(
    company_id: UUID, event_id: UUID, limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0), db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    event_exists = db.scalar(select(MachineryMaintenanceEvent.id).where(
        MachineryMaintenanceEvent.id == event_id, MachineryMaintenanceEvent.company_id == company_id,
    ))
    if event_exists is None:
        raise HTTPException(status_code=404, detail="Maintenance event not found.")
    return db.scalars(select(MachineryMaintenanceFinding).where(
        MachineryMaintenanceFinding.company_id == company_id,
        MachineryMaintenanceFinding.maintenance_event_id == event_id,
    ).order_by(MachineryMaintenanceFinding.created_at.asc(), MachineryMaintenanceFinding.id.asc())
      .offset(offset).limit(limit)).all()


@router.post(
    "/maintenance-findings/{finding_id}/defect-links",
    response_model=MachineryMaintenanceFindingDefectLinkRead,
    status_code=status.HTTP_201_CREATED,
)
def link_maintenance_finding_to_defect(
    company_id: UUID, finding_id: UUID, payload: MachineryMaintenanceFindingDefectLinkCreate,
    request: Request, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    finding = db.scalar(select(MachineryMaintenanceFinding).where(
        MachineryMaintenanceFinding.id == finding_id,
        MachineryMaintenanceFinding.company_id == company_id,
    ))
    if finding is None:
        raise HTTPException(status_code=404, detail="Maintenance finding not found.")
    event = _get_event(db, company_id, finding.maintenance_event_id)
    defect = db.scalar(select(MachineryDefect).where(
        MachineryDefect.id == payload.defect_id,
        MachineryDefect.company_id == company_id,
        MachineryDefect.machinery_asset_id == event.machinery_asset_id,
    ))
    if defect is None:
        raise HTTPException(status_code=404, detail="Defect not found for the maintenance event's machinery asset.")
    link = MachineryMaintenanceFindingDefectLink(
        company_id=company_id, finding_id=finding.id, defect_id=defect.id,
        linked_by_user_id=auth.user.id,
    )
    db.add(link)
    try:
        db.flush()
        _audit_execution(db, auth, request, company_id, event, "machinery_maintenance_finding.defect_linked", {
            "finding_id": str(finding.id), "defect_id": str(defect.id),
        })
        db.commit()
        db.refresh(link)
        return {
            "id": link.id, "company_id": link.company_id, "finding_id": link.finding_id,
            "defect_id": link.defect_id, "linked_by_user_id": link.linked_by_user_id,
            "linked_at": link.linked_at, "defect": defect,
        }
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This finding is already linked to that defect.")
    except Exception:
        db.rollback()
        raise


@router.get(
    "/maintenance-findings/{finding_id}/defect-links",
    response_model=list[MachineryMaintenanceFindingDefectLinkRead],
)
def list_maintenance_finding_defect_links(
    company_id: UUID, finding_id: UUID, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    finding_exists = db.scalar(select(MachineryMaintenanceFinding.id).where(
        MachineryMaintenanceFinding.id == finding_id,
        MachineryMaintenanceFinding.company_id == company_id,
    ))
    if finding_exists is None:
        raise HTTPException(status_code=404, detail="Maintenance finding not found.")
    rows = db.execute(
        select(MachineryMaintenanceFindingDefectLink, MachineryDefect)
        .join(MachineryDefect, (
            MachineryDefect.id == MachineryMaintenanceFindingDefectLink.defect_id
        ) & (MachineryDefect.company_id == MachineryMaintenanceFindingDefectLink.company_id))
        .where(
            MachineryMaintenanceFindingDefectLink.company_id == company_id,
            MachineryMaintenanceFindingDefectLink.finding_id == finding_id,
        )
        .order_by(MachineryMaintenanceFindingDefectLink.linked_at, MachineryMaintenanceFindingDefectLink.id)
    ).all()
    return [
        {
            "id": link.id, "company_id": link.company_id, "finding_id": link.finding_id,
            "defect_id": link.defect_id, "linked_by_user_id": link.linked_by_user_id,
            "linked_at": link.linked_at, "defect": defect,
        }
        for link, defect in rows
    ]
