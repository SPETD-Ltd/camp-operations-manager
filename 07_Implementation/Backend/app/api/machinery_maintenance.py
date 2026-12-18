from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    MachineryAsset,
    MachineryMaintenanceEvent,
    MachineryMaintenancePlan,
    MachineryType,
)
from app.request_context import get_client_ip
from app.schemas.machinery_maintenance import (
    MachineryMaintenanceEventCreate,
    MachineryMaintenanceEventRead,
    MachineryMaintenancePlanCreate,
    MachineryMaintenancePlanRead,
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
    if event_status is not None:
        statement = statement.where(MachineryMaintenanceEvent.status == event_status)
    return db.scalars(
        statement.order_by(
            MachineryMaintenanceEvent.due_at.is_(None),
            MachineryMaintenanceEvent.due_at,
            MachineryMaintenanceEvent.id,
        ).offset(offset).limit(limit)
    ).all()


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
