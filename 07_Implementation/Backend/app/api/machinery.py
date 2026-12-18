from datetime import datetime
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    MachineryAsset,
    MachineryCategory,
    MachineryLifecycleEvent,
    MachineryMeterReading,
    MachineryProjectAssignment,
    MachineryLocationEvent,
    MachineryType,
    Project,
    ProjectLocation,
)
from app.request_context import get_client_ip
from app.schemas.machinery import (
    MachineryAssetCreate,
    MachineryAssetRead,
    MachineryCategoryCreate,
    MachineryCategoryRead,
    MachineryLifecycleChange,
    MachineryLifecycleEventRead,
    MachineryMeterReadingCreate,
    MachineryMeterReadingRead,
    MachineryProjectAssignmentCreate,
    MachineryProjectAssignmentEnd,
    MachineryProjectAssignmentRead,
    MachineryLocationEventCreate,
    MachineryLocationEventRead,
    MachineryTypeCreate,
    MachineryTypeRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event


router = APIRouter(
    prefix="/companies/{company_id}/machinery",
    tags=["Machinery and Equipment"],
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


@router.get("/categories", response_model=list[MachineryCategoryRead])
def list_machinery_categories(
    company_id: UUID,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    statement = select(MachineryCategory).where(
        MachineryCategory.company_id == company_id
    )
    if not include_inactive:
        statement = statement.where(MachineryCategory.is_active.is_(True))
    return db.scalars(
        statement.order_by(MachineryCategory.code, MachineryCategory.id)
    ).all()


@router.post(
    "/categories",
    response_model=MachineryCategoryRead,
    status_code=status.HTTP_201_CREATED,
)
def create_machinery_category(
    company_id: UUID,
    payload: MachineryCategoryCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    category = MachineryCategory(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(category)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_category", category.id,
            "machinery_category.created",
            {"code": category.code, "name": category.name},
        )
        db.commit()
        db.refresh(category)
        return category
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A machinery category with this code already exists.",
        )
    except Exception:
        db.rollback()
        raise


@router.get("/types", response_model=list[MachineryTypeRead])
def list_machinery_types(
    company_id: UUID,
    category_id: UUID | None = None,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    statement = select(MachineryType).where(MachineryType.company_id == company_id)
    if category_id is not None:
        statement = statement.where(MachineryType.category_id == category_id)
    if not include_inactive:
        statement = statement.where(MachineryType.is_active.is_(True))
    return db.scalars(
        statement.order_by(MachineryType.code, MachineryType.id)
    ).all()


@router.post("/types", response_model=MachineryTypeRead, status_code=status.HTTP_201_CREATED)
def create_machinery_type(
    company_id: UUID,
    payload: MachineryTypeCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    category = db.scalar(
        select(MachineryCategory).where(
            MachineryCategory.id == payload.category_id,
            MachineryCategory.company_id == company_id,
            MachineryCategory.is_active.is_(True),
        )
    )
    if category is None:
        raise HTTPException(status_code=404, detail="Active machinery category not found.")
    machinery_type = MachineryType(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(machinery_type)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_type", machinery_type.id,
            "machinery_type.created",
            {"code": machinery_type.code, "name": machinery_type.name, "category_id": str(category.id)},
        )
        db.commit()
        db.refresh(machinery_type)
        return machinery_type
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A machinery type with this code already exists.",
        )
    except Exception:
        db.rollback()
        raise


@router.get("/assets", response_model=list[MachineryAssetRead])
def list_machinery_assets(
    company_id: UUID,
    machinery_type_id: UUID | None = None,
    lifecycle_status: str | None = Query(default=None, pattern="^(active|retired|disposed|sold|lost)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    statement = select(MachineryAsset).where(MachineryAsset.company_id == company_id)
    if machinery_type_id is not None:
        statement = statement.where(MachineryAsset.machinery_type_id == machinery_type_id)
    if lifecycle_status is not None:
        statement = statement.where(MachineryAsset.lifecycle_status == lifecycle_status)
    return db.scalars(
        statement.order_by(MachineryAsset.asset_code, MachineryAsset.id)
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("/assets", response_model=MachineryAssetRead, status_code=status.HTTP_201_CREATED)
def create_machinery_asset(
    company_id: UUID,
    payload: MachineryAssetCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    machinery_type = db.scalar(
        select(MachineryType).where(
            MachineryType.id == payload.machinery_type_id,
            MachineryType.company_id == company_id,
            MachineryType.is_active.is_(True),
        )
    )
    if machinery_type is None:
        raise HTTPException(status_code=404, detail="Active machinery type not found.")
    asset = MachineryAsset(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(asset)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_asset", asset.id,
            "machinery_asset.registered",
            {
                "asset_code": asset.asset_code,
                "name": asset.name,
                "machinery_type_id": str(asset.machinery_type_id),
            },
        )
        db.commit()
        db.refresh(asset)
        return asset
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The asset code, serial number or registration number is already registered.",
        )
    except Exception:
        db.rollback()
        raise


@router.get(
    "/assets/{asset_id}/lifecycle-events",
    response_model=list[MachineryLifecycleEventRead],
)
def list_machinery_asset_lifecycle_events(
    company_id: UUID,
    asset_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset = db.scalar(
        select(MachineryAsset).where(
            MachineryAsset.id == asset_id,
            MachineryAsset.company_id == company_id,
        )
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    return db.scalars(
        select(MachineryLifecycleEvent)
        .where(
            MachineryLifecycleEvent.company_id == company_id,
            MachineryLifecycleEvent.machinery_asset_id == asset_id,
        )
        .order_by(MachineryLifecycleEvent.effective_at, MachineryLifecycleEvent.id)
    ).all()


@router.post(
    "/assets/{asset_id}/lifecycle-events",
    response_model=MachineryLifecycleEventRead,
    status_code=status.HTTP_201_CREATED,
)
def record_machinery_asset_lifecycle_event(
    company_id: UUID,
    asset_id: UUID,
    payload: MachineryLifecycleChange,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset = db.scalar(
        select(MachineryAsset).where(
            MachineryAsset.id == asset_id,
            MachineryAsset.company_id == company_id,
        ).with_for_update()
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    if payload.status == asset.lifecycle_status:
        raise HTTPException(
            status_code=409,
            detail="The asset already has this lifecycle status.",
        )
    latest = db.scalar(
        select(MachineryLifecycleEvent)
        .where(
            MachineryLifecycleEvent.company_id == company_id,
            MachineryLifecycleEvent.machinery_asset_id == asset_id,
        )
        .order_by(MachineryLifecycleEvent.effective_at.desc())
        .limit(1)
    )
    if latest is not None and payload.effective_at <= latest.effective_at:
        raise HTTPException(
            status_code=409,
            detail="A lifecycle event must be later than the previous event.",
        )
    event = MachineryLifecycleEvent(
        company_id=company_id,
        machinery_asset_id=asset_id,
        status=payload.status,
        effective_at=payload.effective_at,
        reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    previous_status = asset.lifecycle_status
    asset.lifecycle_status = payload.status
    db.add(event)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_asset", asset.id,
            "machinery_asset.lifecycle_changed",
            {
                "previous_status": previous_status,
                "new_status": asset.lifecycle_status,
                "effective_at": payload.effective_at.isoformat(),
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A lifecycle event already exists for this asset and effective time.",
        )
    except Exception:
        db.rollback()
        raise




@router.get(
    "/assets/{asset_id}/project-assignments",
    response_model=list[MachineryProjectAssignmentRead],
)
def list_machinery_project_assignments(
    company_id: UUID,
    asset_id: UUID,
    include_history: bool = False,
    as_of: datetime | None = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset = db.scalar(select(MachineryAsset.id).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ))
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    target = as_of or datetime.now().astimezone()
    if target.tzinfo is None or target.utcoffset() is None:
        raise HTTPException(status_code=422, detail="The as_of timestamp must include a timezone.")
    statement = select(MachineryProjectAssignment).where(
        MachineryProjectAssignment.company_id == company_id,
        MachineryProjectAssignment.machinery_asset_id == asset_id,
    )
    if not include_history:
        statement = statement.where(
            MachineryProjectAssignment.start_at <= target,
            (MachineryProjectAssignment.end_at.is_(None))
            | (MachineryProjectAssignment.end_at > target),
        )
    return db.scalars(
        statement.order_by(MachineryProjectAssignment.start_at.desc(), MachineryProjectAssignment.id)
    ).all()


@router.post(
    "/assets/{asset_id}/project-assignments",
    response_model=MachineryProjectAssignmentRead,
    status_code=status.HTTP_201_CREATED,
)
def assign_machinery_to_project(
    company_id: UUID,
    asset_id: UUID,
    payload: MachineryProjectAssignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset = db.scalar(select(MachineryAsset).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ).with_for_update())
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    if asset.lifecycle_status != "active":
        raise HTTPException(status_code=409, detail="Only active machinery assets can be assigned to a project.")
    project = db.scalar(select(Project).where(
        Project.id == payload.project_id,
        Project.company_id == company_id,
    ).with_for_update())
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(status_code=409, detail="Machinery cannot be assigned to an inactive or closed project.")
    existing = db.scalars(select(MachineryProjectAssignment).where(
        MachineryProjectAssignment.company_id == company_id,
        MachineryProjectAssignment.machinery_asset_id == asset_id,
    ).with_for_update()).all()
    if any(item.end_at is None or item.end_at > payload.start_at for item in existing):
        raise HTTPException(status_code=409, detail="The machinery asset already has an overlapping project assignment.")
    assignment = MachineryProjectAssignment(
        company_id=company_id,
        machinery_asset_id=asset_id,
        project_id=project.id,
        start_at=payload.start_at,
        assigned_by_user_id=auth.user.id,
        purpose=payload.purpose,
        notes=payload.notes,
    )
    db.add(assignment)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_project_assignment", assignment.id,
            "machinery_project_assignment.created",
            {"asset_id": str(asset_id), "project_id": str(project.id),
             "start_at": assignment.start_at.isoformat(), "purpose": assignment.purpose},
        )
        db.commit()
        db.refresh(assignment)
        return assignment
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The machinery project assignment conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/assets/{asset_id}/project-assignments/{assignment_id}/end",
    response_model=MachineryProjectAssignmentRead,
)
def end_machinery_project_assignment(
    company_id: UUID,
    asset_id: UUID,
    assignment_id: UUID,
    payload: MachineryProjectAssignmentEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset = db.scalar(select(MachineryAsset).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ).with_for_update())
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    assignment = db.scalar(select(MachineryProjectAssignment).where(
        MachineryProjectAssignment.id == assignment_id,
        MachineryProjectAssignment.company_id == company_id,
        MachineryProjectAssignment.machinery_asset_id == asset_id,
    ).with_for_update())
    if assignment is None:
        raise HTTPException(status_code=404, detail="Machinery project assignment not found.")
    if assignment.end_at is not None:
        raise HTTPException(status_code=409, detail="This machinery project assignment has already ended.")
    if payload.end_at <= assignment.start_at:
        raise HTTPException(status_code=422, detail="Assignment end must be later than its start.")
    assignment.end_at = payload.end_at
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_project_assignment", assignment.id,
            "machinery_project_assignment.ended", {"end_at": payload.end_at.isoformat()},
        )
        db.commit()
        db.refresh(assignment)
        return assignment
    except Exception:
        db.rollback()
        raise


@router.get(
    "/assets/{asset_id}/location-events",
    response_model=list[MachineryLocationEventRead],
)
def list_machinery_location_events(
    company_id: UUID,
    asset_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset = db.scalar(select(MachineryAsset.id).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ))
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    return db.scalars(
        select(MachineryLocationEvent).where(
            MachineryLocationEvent.company_id == company_id,
            MachineryLocationEvent.machinery_asset_id == asset_id,
        ).order_by(MachineryLocationEvent.effective_at.desc(), MachineryLocationEvent.id.desc())
        .offset(offset).limit(limit)
    ).all()


@router.post(
    "/assets/{asset_id}/location-events",
    response_model=MachineryLocationEventRead,
    status_code=status.HTTP_201_CREATED,
)
def record_machinery_location_event(
    company_id: UUID,
    asset_id: UUID,
    payload: MachineryLocationEventCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset = db.scalar(select(MachineryAsset).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ).with_for_update())
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    if asset.lifecycle_status != "active":
        raise HTTPException(status_code=409, detail="Location cannot be changed for an inactive machinery asset.")
    latest = db.scalar(select(MachineryLocationEvent).where(
        MachineryLocationEvent.company_id == company_id,
        MachineryLocationEvent.machinery_asset_id == asset_id,
    ).order_by(MachineryLocationEvent.effective_at.desc(), MachineryLocationEvent.id.desc()).limit(1))
    if latest is not None and payload.effective_at <= latest.effective_at:
        raise HTTPException(status_code=409, detail="A machinery location event must be later than the previous event.")
    destination = None
    if payload.to_location_id is not None:
        destination = db.scalar(select(ProjectLocation).where(
            ProjectLocation.id == payload.to_location_id,
            ProjectLocation.company_id == company_id,
            ProjectLocation.is_active.is_(True),
        ).with_for_update())
        if destination is None:
            raise HTTPException(status_code=404, detail="Active company project location not found.")
    if payload.event_type in {"arrival", "transfer"} and destination is None:
        raise HTTPException(status_code=422, detail="Arrival and transfer events require a registered destination location.")
    if payload.event_type in {"departure", "external_service"} and not payload.external_location_name:
        raise HTTPException(status_code=422, detail="This location event requires an external location name.")
    from_location_id = latest.to_location_id if latest is not None else None
    if from_location_id is not None and from_location_id == payload.to_location_id:
        raise HTTPException(status_code=409, detail="The machinery asset is already recorded at this location.")
    event = MachineryLocationEvent(
        company_id=company_id,
        machinery_asset_id=asset_id,
        event_type=payload.event_type,
        from_location_id=from_location_id,
        to_location_id=payload.to_location_id,
        external_location_name=payload.external_location_name,
        effective_at=payload.effective_at,
        reason=payload.reason,
        notes=payload.notes,
        recorded_by_user_id=auth.user.id,
    )
    db.add(event)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_location_event", event.id,
            "machinery_location_event.recorded",
            {"asset_id": str(asset_id), "event_type": event.event_type,
             "from_location_id": str(from_location_id) if from_location_id else None,
             "to_location_id": str(event.to_location_id) if event.to_location_id else None,
             "external_location_name": event.external_location_name,
             "effective_at": event.effective_at.isoformat(), "reason": event.reason},
        )
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The machinery location event conflicts with existing asset data.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/assets/{asset_id}/meter-readings",
    response_model=MachineryMeterReadingRead,
    status_code=status.HTTP_201_CREATED,
)
def record_machinery_meter_reading(
    company_id: UUID,
    asset_id: UUID,
    payload: MachineryMeterReadingCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset = db.scalar(
        select(MachineryAsset).where(
            MachineryAsset.id == asset_id,
            MachineryAsset.company_id == company_id,
        ).with_for_update()
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    machinery_type = db.scalar(
        select(MachineryType).where(
            MachineryType.id == asset.machinery_type_id,
            MachineryType.company_id == company_id,
        )
    )
    expected_meter_type = machinery_type.meter_type
    if expected_meter_type == "none":
        raise HTTPException(status_code=409, detail="This machinery type does not use a meter.")
    if payload.meter_type != expected_meter_type:
        raise HTTPException(
            status_code=422,
            detail=f"This asset requires meter type '{expected_meter_type}'.",
        )
    readings = db.scalars(
        select(MachineryMeterReading).where(
            MachineryMeterReading.company_id == company_id,
            MachineryMeterReading.machinery_asset_id == asset_id,
            MachineryMeterReading.meter_type == payload.meter_type,
        ).order_by(MachineryMeterReading.reading_at, MachineryMeterReading.id)
    ).all()
    for existing in readings:
        if existing.reading_at == payload.reading_at:
            raise HTTPException(status_code=409, detail="A meter reading already exists at this timestamp.")
        if existing.reading_at < payload.reading_at and existing.reading_value > payload.reading_value:
            raise HTTPException(status_code=422, detail="A meter reading cannot be lower than an earlier recorded reading.")
        if existing.reading_at > payload.reading_at and existing.reading_value < payload.reading_value:
            raise HTTPException(status_code=422, detail="A backdated meter reading cannot exceed a later recorded reading.")
    reading = MachineryMeterReading(
        company_id=company_id,
        machinery_asset_id=asset_id,
        meter_type=payload.meter_type,
        reading_value=payload.reading_value,
        unit=payload.unit,
        reading_at=payload.reading_at,
        source=payload.source,
        recorded_by_user_id=auth.user.id,
        notes=payload.notes,
    )
    db.add(reading)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_meter_reading", reading.id,
            "machinery_meter_reading.recorded",
            {
                "asset_id": str(asset_id),
                "meter_type": reading.meter_type,
                "reading_value": str(reading.reading_value),
                "unit": reading.unit,
                "reading_at": reading.reading_at.isoformat(),
                "source": reading.source,
            },
        )
        db.commit()
        db.refresh(reading)
        return reading
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The meter reading conflicts with existing asset data.")
    except Exception:
        db.rollback()
        raise


@router.get(
    "/assets/{asset_id}/meter-readings",
    response_model=list[MachineryMeterReadingRead],
)
def list_machinery_meter_readings(
    company_id: UUID,
    asset_id: UUID,
    meter_type: str | None = Query(default=None, pattern="^(hour_meter|odometer|other)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset = db.scalar(select(MachineryAsset.id).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ))
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    statement = select(MachineryMeterReading).where(
        MachineryMeterReading.company_id == company_id,
        MachineryMeterReading.machinery_asset_id == asset_id,
    )
    if meter_type is not None:
        statement = statement.where(MachineryMeterReading.meter_type == meter_type)
    return db.scalars(
        statement.order_by(MachineryMeterReading.reading_at.desc(), MachineryMeterReading.id.desc())
        .offset(offset).limit(limit)
    ).all()
