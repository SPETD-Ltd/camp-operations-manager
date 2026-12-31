from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import and_, func, select, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    CompetencyDefinition,
    CompanyMembership,
    Employee,
    EmployeeCompetencyAssessment,
    EmployeeOperationalAuthorisation,
    User,
    MachineryAsset,
    MachineryCategory,
    MachineryLifecycleEvent,
    MachineryMeterReading,
    MachineryMeterReadingCorrection,
    MachineryOperatorAssignment,
    MachineryProjectAssignment,
    MachineryTypeAuthorisationRequirement,
    MachineryLocationEvent,
    MachineryType,
    Project,
    ProjectLocation,
    Site,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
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
    MachineryMeterReadingCorrectionCreate,
    MachineryMeterReadingCorrectionRead,
    MachineryMeterReadingEffectiveRead,
    MachineryMeterUsageIntervalRead,
    MachineryOperatorAssignmentCreate,
    MachineryOperatorAssignmentEnd,
    MachineryOperatorAssignmentRead,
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
    _require_no_project_safety_restrictions(
        db, company_id, project.id, payload.start_at
    )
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
    "/assets/{asset_id}/location",
    response_model=MachineryLocationEventRead | None,
)
def get_machinery_location_as_of(
    company_id: UUID,
    asset_id: UUID,
    at: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset = db.scalar(select(MachineryAsset.id).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ))
    if asset is None:
        raise HTTPException(status_code=404, detail="Machinery asset not found.")
    if at is not None and (at.tzinfo is None or at.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The location lookup timestamp must include a timezone.")
    statement = select(MachineryLocationEvent).where(
        MachineryLocationEvent.company_id == company_id,
        MachineryLocationEvent.machinery_asset_id == asset_id,
    )
    if at is not None:
        statement = statement.where(MachineryLocationEvent.effective_at <= at)
    return db.scalar(
        statement.order_by(
            MachineryLocationEvent.effective_at.desc(),
            MachineryLocationEvent.id.desc(),
        ).limit(1)
    )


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
    if payload.event_type in {"arrival", "transfer"} and destination is not None:
        _require_no_location_safety_restriction(
            db, company_id, destination.id, payload.effective_at
        )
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



def _valid_operator_authorisations(db, company_id, employee_id, machinery_type, at_start, at_end):
    requirements = db.scalars(select(MachineryTypeAuthorisationRequirement).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.machinery_type_id == machinery_type.id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
    )).all()
    grants = db.scalars(select(EmployeeOperationalAuthorisation).where(
        EmployeeOperationalAuthorisation.company_id == company_id,
        EmployeeOperationalAuthorisation.employee_id == employee_id,
        EmployeeOperationalAuthorisation.status == "active",
        EmployeeOperationalAuthorisation.scope_type == "equipment_type",
        EmployeeOperationalAuthorisation.scope_code == machinery_type.code,
        EmployeeOperationalAuthorisation.effective_start_date <= at_start.date(),
        (EmployeeOperationalAuthorisation.expiry_date.is_(None))
        | (EmployeeOperationalAuthorisation.expiry_date >= (at_end.date() if at_end else at_start.date())),
    )).all()
    valid = []
    for grant in grants:
        definition = db.scalar(select(AuthorisationDefinition).where(
            AuthorisationDefinition.id == grant.authorisation_definition_id,
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.is_active.is_(True),
            AuthorisationDefinition.scope_type == "equipment_type",
        ))
        if definition is not None:
            valid.append(grant)
    for requirement in requirements:
        if not any(
            grant.authorisation_definition_id == requirement.authorisation_definition_id
            and grant.authorisation_level.upper() == requirement.minimum_authorisation_level.upper()
            for grant in valid
        ):
            raise HTTPException(
                status_code=409,
                detail="The employee does not hold every required, current authorisation for this machinery type.",
            )
    if not requirements and machinery_type.requires_operator_authorisation:
        raise HTTPException(
            status_code=409,
            detail="Required operator authorisations have not yet been configured for this machinery type.",
        )
    return valid



def _require_no_operator_safety_restrictions(
    db, company_id, employee_id, asset_id, machinery_type, at_start, at_end
):
    period_end = at_end or at_start
    restrictions = db.execute(
        select(SafetyOperationalRestriction, SafetyRestrictionTarget)
        .join(
            SafetyRestrictionTarget,
            (SafetyRestrictionTarget.restriction_id == SafetyOperationalRestriction.id)
            & (SafetyRestrictionTarget.company_id == SafetyOperationalRestriction.company_id),
        )
        .where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            SafetyOperationalRestriction.imposed_at <= period_end,
            (SafetyOperationalRestriction.expires_at.is_(None))
            | (SafetyOperationalRestriction.expires_at >= at_start),
            (SafetyOperationalRestriction.scope_code.is_(None))
            | (SafetyOperationalRestriction.scope_code == machinery_type.code),
            (
                (SafetyRestrictionTarget.target_type == "employee")
                & (SafetyRestrictionTarget.employee_id == employee_id)
                & SafetyOperationalRestriction.restriction_type.in_(
                    {"employee_task_restricted", "activity_suspended"}
                )
            )
            | (
                (SafetyRestrictionTarget.target_type == "machine")
                & (SafetyRestrictionTarget.machinery_asset_id == asset_id)
                & (SafetyOperationalRestriction.restriction_type == "machinery_prohibited")
            ),
        )
        .limit(1)
    ).first()
    if restrictions is not None:
        raise HTTPException(
            status_code=409,
            detail="An active safety restriction prevents this machinery assignment for the selected employee or machinery.",
        )


def _require_no_project_safety_restrictions(db, company_id, project_id, at):
    restriction = db.scalar(
        select(SafetyOperationalRestriction)
        .join(
            SafetyRestrictionTarget,
            (SafetyRestrictionTarget.restriction_id == SafetyOperationalRestriction.id)
            & (SafetyRestrictionTarget.company_id == SafetyOperationalRestriction.company_id),
        )
        .where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            SafetyOperationalRestriction.restriction_type == "activity_suspended",
            SafetyOperationalRestriction.imposed_at <= at,
            (SafetyOperationalRestriction.expires_at.is_(None))
            | (SafetyOperationalRestriction.expires_at >= at),
            SafetyRestrictionTarget.company_id == company_id,
            SafetyRestrictionTarget.target_type == "project",
            SafetyRestrictionTarget.project_id == project_id,
        )
        .limit(1)
    )
    if restriction is not None:
        raise HTTPException(
            status_code=409,
            detail="An active safety restriction suspends activity on this project; machinery cannot be assigned.",
        )


def _require_no_location_safety_restriction(db, company_id, location_id, at):
    restriction = db.scalar(
        select(SafetyOperationalRestriction)
        .join(
            SafetyRestrictionTarget,
            (SafetyRestrictionTarget.restriction_id == SafetyOperationalRestriction.id)
            & (SafetyRestrictionTarget.company_id == SafetyOperationalRestriction.company_id),
        )
        .where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            SafetyOperationalRestriction.restriction_type == "location_access_restricted",
            SafetyOperationalRestriction.imposed_at <= at,
            (SafetyOperationalRestriction.expires_at.is_(None))
            | (SafetyOperationalRestriction.expires_at >= at),
            SafetyRestrictionTarget.company_id == company_id,
            SafetyRestrictionTarget.target_type == "location",
            SafetyRestrictionTarget.project_location_id == location_id,
        )
        .limit(1)
    )
    if restriction is not None:
        raise HTTPException(
            status_code=409,
            detail="An active safety restriction prohibits machinery access to this location.",
        )


@router.get(
    "/operator-assignments",
    response_model=list[MachineryOperatorAssignmentRead],
)
def list_company_machinery_operator_assignments(
    company_id: UUID,
    employee_id: UUID | None = None,
    supervisor_employee_id: UUID | None = None,
    machinery_asset_id: UUID | None = None,
    machinery_type_id: UUID | None = None,
    assigned_by_user_id: UUID | None = None,
    assigned_by_username_contains: str | None = Query(default=None, min_length=1, max_length=80),
    assigned_by_user_is_active: bool | None = None,
    assigned_by_membership_is_active: bool | None = None,
    created_on_or_after: date | None = None,
    created_on_or_before: date | None = None,
    has_end_at: bool | None = None,
    has_supervisor: bool | None = None,
    has_supervisor_authorisation: bool | None = None,
    ended_on_or_after: date | None = None,
    ended_on_or_before: date | None = None,
    operator_is_active: bool | None = None,
    supervisor_is_active: bool | None = None,
    authorisation_id: UUID | None = None,
    supervisor_authorisation_id: UUID | None = None,
    operator_authorisation_definition_id: UUID | None = None,
    supervisor_authorisation_definition_id: UUID | None = None,
    operator_authorisation_assessment_id: UUID | None = None,
    supervisor_authorisation_assessment_id: UUID | None = None,
    operator_authorisation_assessment_competency_definition_id: UUID | None = None,
    supervisor_authorisation_assessment_competency_definition_id: UUID | None = None,
    operator_authorisation_assessment_competency_definition_code: str | None = Query(default=None, min_length=1, max_length=50),
    supervisor_authorisation_assessment_competency_definition_code: str | None = Query(default=None, min_length=1, max_length=50),
    operator_authorisation_assessment_competency_category_code: str | None = Query(default=None, min_length=1, max_length=60),
    supervisor_authorisation_assessment_competency_category_code: str | None = Query(default=None, min_length=1, max_length=60),
    operator_authorisation_assessment_competency_definition_name_contains: str | None = Query(default=None, min_length=1, max_length=160),
    supervisor_authorisation_assessment_competency_definition_name_contains: str | None = Query(default=None, min_length=1, max_length=160),
    operator_authorisation_assessment_competency_definition_description_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_assessment_competency_definition_description_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_assessment_competency_definition_is_active: bool | None = None,
    supervisor_authorisation_assessment_competency_definition_is_active: bool | None = None,
    operator_authorisation_assessment_findings_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_assessment_findings_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_assessment_observed_conditions_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_assessment_observed_conditions_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_assessment_limitations_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_assessment_limitations_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_assessment_recommended_development_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_assessment_recommended_development_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_assessment_follow_up_action_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_assessment_follow_up_action_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_assessment_evidence_summary_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_assessment_evidence_summary_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_assessment_previous_assessment_id: UUID | None = None,
    supervisor_authorisation_assessment_previous_assessment_id: UUID | None = None,
    operator_authorisation_assessment_has_previous_assessment: bool | None = None,
    supervisor_authorisation_assessment_has_previous_assessment: bool | None = None,
    operator_authorisation_assessment_assessor_user_id: UUID | None = None,
    supervisor_authorisation_assessment_assessor_user_id: UUID | None = None,
    operator_authorisation_assessment_assessor_username_contains: str | None = Query(default=None, min_length=1, max_length=80),
    supervisor_authorisation_assessment_assessor_username_contains: str | None = Query(default=None, min_length=1, max_length=80),
    operator_authorisation_assessment_assessor_is_active: bool | None = None,
    supervisor_authorisation_assessment_assessor_is_active: bool | None = None,
    operator_authorisation_assessment_assessor_membership_is_active: bool | None = None,
    supervisor_authorisation_assessment_assessor_membership_is_active: bool | None = None,
    operator_authorisation_assessment_outcome: str | None = Query(default=None, pattern="^(demonstrated|developing|not_demonstrated|inconclusive)$"),
    supervisor_authorisation_assessment_outcome: str | None = Query(default=None, pattern="^(demonstrated|developing|not_demonstrated|inconclusive)$"),
    operator_authorisation_assessment_method: str | None = Query(default=None, pattern="^(direct_observation|practical_demonstration|supervised_operation|completed_work_review|technical_evaluation|formal_examination|external_qualification|team_leader_feedback|management_assessment)$"),
    supervisor_authorisation_assessment_method: str | None = Query(default=None, pattern="^(direct_observation|practical_demonstration|supervised_operation|completed_work_review|technical_evaluation|formal_examination|external_qualification|team_leader_feedback|management_assessment)$"),
    operator_authorisation_assessment_level: str | None = Query(default=None, min_length=1, max_length=50),
    supervisor_authorisation_assessment_level: str | None = Query(default=None, min_length=1, max_length=50),
    operator_authorisation_assessment_assessed_on_or_after: date | None = None,
    operator_authorisation_assessment_assessed_on_or_before: date | None = None,
    supervisor_authorisation_assessment_assessed_on_or_after: date | None = None,
    supervisor_authorisation_assessment_assessed_on_or_before: date | None = None,
    operator_authorisation_assessment_review_on_or_after: date | None = None,
    operator_authorisation_assessment_review_on_or_before: date | None = None,
    supervisor_authorisation_assessment_review_on_or_after: date | None = None,
    supervisor_authorisation_assessment_review_on_or_before: date | None = None,
    operator_authorisation_assessment_has_next_review_date: bool | None = None,
    supervisor_authorisation_assessment_has_next_review_date: bool | None = None,
    operator_authorisation_assessment_has_follow_up_action: bool | None = None,
    supervisor_authorisation_assessment_has_follow_up_action: bool | None = None,
    operator_authorisation_assessment_has_limitations: bool | None = None,
    supervisor_authorisation_assessment_has_limitations: bool | None = None,
    operator_authorisation_assessment_has_evidence_summary: bool | None = None,
    supervisor_authorisation_assessment_has_evidence_summary: bool | None = None,
    operator_authorisation_assessment_has_recommended_development: bool | None = None,
    supervisor_authorisation_assessment_has_recommended_development: bool | None = None,
    operator_authorisation_assessment_has_observed_conditions: bool | None = None,
    supervisor_authorisation_assessment_has_observed_conditions: bool | None = None,
    operator_authorisation_assessment_has_findings: bool | None = None,
    supervisor_authorisation_assessment_has_findings: bool | None = None,
    operator_authorisation_assessment_review_is_overdue: bool | None = None,
    supervisor_authorisation_assessment_review_is_overdue: bool | None = None,
    operator_authorisation_level: str | None = Query(default=None, min_length=1, max_length=50),
    supervisor_authorisation_level: str | None = Query(default=None, min_length=1, max_length=50),
    operator_authorisation_status: str | None = Query(default=None, pattern="^(active|suspended|withdrawn)$"),
    supervisor_authorisation_status: str | None = Query(default=None, pattern="^(active|suspended|withdrawn)$"),
    operator_authorisation_expires_on_or_before: date | None = None,
    supervisor_authorisation_expires_on_or_before: date | None = None,
    operator_authorisation_granted_on_or_after: date | None = None,
    operator_authorisation_granted_on_or_before: date | None = None,
    supervisor_authorisation_granted_on_or_after: date | None = None,
    supervisor_authorisation_granted_on_or_before: date | None = None,
    operator_authorisation_granted_by_user_id: UUID | None = None,
    supervisor_authorisation_granted_by_user_id: UUID | None = None,
    operator_authorisation_expires_on_or_after: date | None = None,
    supervisor_authorisation_expires_on_or_after: date | None = None,
    operator_authorisation_has_expiry: bool | None = None,
    supervisor_authorisation_has_expiry: bool | None = None,
    operator_authorisation_is_expired: bool | None = None,
    supervisor_authorisation_is_expired: bool | None = None,
    operator_authorisation_effective_on_or_after: date | None = None,
    supervisor_authorisation_effective_on_or_after: date | None = None,
    operator_authorisation_effective_on_or_before: date | None = None,
    supervisor_authorisation_effective_on_or_before: date | None = None,
    operator_authorisation_reason_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_reason_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_has_grant_reason: bool | None = None,
    supervisor_authorisation_has_grant_reason: bool | None = None,
    operator_authorisation_conditions_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_conditions_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_restrictions_contains: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_restrictions_contains: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_scope_type: str | None = Query(default=None, pattern="^(activity|equipment_type|site|project)$"),
    supervisor_authorisation_scope_type: str | None = Query(default=None, pattern="^(activity|equipment_type|site|project)$"),
    operator_authorisation_scope_code: str | None = Query(default=None, min_length=1, max_length=200),
    supervisor_authorisation_scope_code: str | None = Query(default=None, min_length=1, max_length=200),
    operator_authorisation_site_id: UUID | None = None,
    supervisor_authorisation_site_id: UUID | None = None,
    operator_authorisation_project_id: UUID | None = None,
    supervisor_authorisation_project_id: UUID | None = None,
    asset_lifecycle_status: str | None = Query(default=None, pattern="^(active|retired|disposed|sold|lost)$"),
    assignment_type: str | None = Query(default=None, pattern="^(independent|supervised|trainee|relief)$"),
    as_of: datetime | None = None,
    from_at: datetime | None = None,
    to_at: datetime | None = None,
    include_history: bool = False,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """List company machinery operator assignments, optionally filtered by operator and effective period."""
    require_company_permission(db, auth, company_id, "machinery.read")
    for label, value in (
        ("operator_authorisation_level", operator_authorisation_level),
        ("supervisor_authorisation_level", supervisor_authorisation_level),
    ):
        if value is not None and not value.strip():
            raise HTTPException(
                status_code=422,
                detail=f"The {label} filter must contain a non-whitespace authorisation level.",
            )
    if operator_authorisation_level is not None:
        operator_authorisation_level = operator_authorisation_level.strip().upper()
    if supervisor_authorisation_level is not None:
        supervisor_authorisation_level = supervisor_authorisation_level.strip().upper()
    for label, value in (
        ("operator_authorisation_assessment_level", operator_authorisation_assessment_level),
        ("supervisor_authorisation_assessment_level", supervisor_authorisation_assessment_level),
    ):
        if value is not None and not value.strip():
            raise HTTPException(
                status_code=422,
                detail=f"The {label} filter must contain a non-whitespace assessment level.",
            )
    if operator_authorisation_assessment_level is not None:
        operator_authorisation_assessment_level = operator_authorisation_assessment_level.strip().upper()
    if supervisor_authorisation_assessment_level is not None:
        supervisor_authorisation_assessment_level = supervisor_authorisation_assessment_level.strip().upper()
    for label, value in (
        ("operator_authorisation_reason_contains", operator_authorisation_reason_contains),
        ("supervisor_authorisation_reason_contains", supervisor_authorisation_reason_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(
                status_code=422,
                detail=f"The {label} filter must contain non-whitespace text.",
            )
    for label, value in (
        ("operator_authorisation_conditions_contains", operator_authorisation_conditions_contains),
        ("supervisor_authorisation_conditions_contains", supervisor_authorisation_conditions_contains),
        ("operator_authorisation_restrictions_contains", operator_authorisation_restrictions_contains),
        ("supervisor_authorisation_restrictions_contains", supervisor_authorisation_restrictions_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(
                status_code=422,
                detail=f"The {label} filter must contain non-whitespace text.",
            )
    for label, value in (
        ("operator_authorisation_scope_code", operator_authorisation_scope_code),
        ("supervisor_authorisation_scope_code", supervisor_authorisation_scope_code),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_scope_code is not None:
        operator_authorisation_scope_code = operator_authorisation_scope_code.strip()
    if supervisor_authorisation_scope_code is not None:
        supervisor_authorisation_scope_code = supervisor_authorisation_scope_code.strip()
    if created_on_or_after is not None and created_on_or_before is not None and created_on_or_after > created_on_or_before:
        raise HTTPException(status_code=422, detail="The operator assignment creation-date range must end on or after it starts.")
    if ended_on_or_after is not None and ended_on_or_before is not None and ended_on_or_after > ended_on_or_before:
        raise HTTPException(status_code=422, detail="The operator assignment end-date range must end on or after it starts.")
    if assigned_by_username_contains is not None:
        if not assigned_by_username_contains.strip():
            raise HTTPException(status_code=422, detail="The assignment creator username filter must contain non-whitespace text.")
        assigned_by_username_contains = assigned_by_username_contains.strip()
    if assigned_by_user_id is not None and db.scalar(select(CompanyMembership.id).where(
        CompanyMembership.user_id == assigned_by_user_id,
        CompanyMembership.company_id == company_id,
    )) is None:
        raise HTTPException(status_code=404, detail="The operator assignment creator was not found in this company.")
    for label, grantor_user_id in (
        ("operator", operator_authorisation_granted_by_user_id),
        ("supervisor", supervisor_authorisation_granted_by_user_id),
    ):
        if grantor_user_id is not None and db.scalar(select(CompanyMembership.id).where(
            CompanyMembership.user_id == grantor_user_id,
            CompanyMembership.company_id == company_id,
        )) is None:
            raise HTTPException(status_code=404, detail=f"The {label} authorisation grantor was not found in this company.")
    if employee_id is not None:
        employee_exists = db.scalar(select(Employee.id).where(
            Employee.id == employee_id, Employee.company_id == company_id
        ))
        if employee_exists is None:
            raise HTTPException(status_code=404, detail="Operator employee not found.")
    if supervisor_employee_id is not None:
        supervisor_exists = db.scalar(select(Employee.id).where(
            Employee.id == supervisor_employee_id, Employee.company_id == company_id
        ))
        if supervisor_exists is None:
            raise HTTPException(status_code=404, detail="Supervisor employee not found.")
    if machinery_asset_id is not None:
        asset_exists = db.scalar(select(MachineryAsset.id).where(
            MachineryAsset.id == machinery_asset_id,
            MachineryAsset.company_id == company_id,
        ))
        if asset_exists is None:
            raise HTTPException(status_code=404, detail="Machinery asset not found.")
    if authorisation_id is not None:
        authorisation_exists = db.scalar(select(EmployeeOperationalAuthorisation.id).where(
            EmployeeOperationalAuthorisation.id == authorisation_id,
            EmployeeOperationalAuthorisation.company_id == company_id,
        ))
        if authorisation_exists is None:
            raise HTTPException(status_code=404, detail="Operator authorisation not found.")
    if supervisor_authorisation_id is not None:
        supervisor_authorisation_exists = db.scalar(select(EmployeeOperationalAuthorisation.id).where(
            EmployeeOperationalAuthorisation.id == supervisor_authorisation_id,
            EmployeeOperationalAuthorisation.company_id == company_id,
        ))
        if supervisor_authorisation_exists is None:
            raise HTTPException(status_code=404, detail="Supervisor authorisation not found.")
    if operator_authorisation_definition_id is not None:
        definition_exists = db.scalar(select(AuthorisationDefinition.id).where(
            AuthorisationDefinition.id == operator_authorisation_definition_id,
            AuthorisationDefinition.company_id == company_id,
        ))
        if definition_exists is None:
            raise HTTPException(status_code=404, detail="Operator authorisation definition not found.")
    if supervisor_authorisation_definition_id is not None:
        definition_exists = db.scalar(select(AuthorisationDefinition.id).where(
            AuthorisationDefinition.id == supervisor_authorisation_definition_id,
            AuthorisationDefinition.company_id == company_id,
        ))
        if definition_exists is None:
            raise HTTPException(status_code=404, detail="Supervisor authorisation definition not found.")
    for label, lower_date, upper_date in (
        ("operator", operator_authorisation_assessment_assessed_on_or_after, operator_authorisation_assessment_assessed_on_or_before),
        ("supervisor", supervisor_authorisation_assessment_assessed_on_or_after, supervisor_authorisation_assessment_assessed_on_or_before),
    ):
        if lower_date is not None and upper_date is not None and lower_date > upper_date:
            raise HTTPException(
                status_code=422,
                detail=f"The {label} authorisation assessment date range must end on or after it starts.",
            )
    for label, lower_date, upper_date in (
        ("operator", operator_authorisation_assessment_review_on_or_after, operator_authorisation_assessment_review_on_or_before),
        ("supervisor", supervisor_authorisation_assessment_review_on_or_after, supervisor_authorisation_assessment_review_on_or_before),
    ):
        if lower_date is not None and upper_date is not None and lower_date > upper_date:
            raise HTTPException(
                status_code=422,
                detail=f"The {label} authorisation assessment review-date range must end on or after it starts.",
            )
        if lower_date is not None and upper_date is not None and lower_date > upper_date:
            raise HTTPException(
                status_code=422,
                detail=f"The {label} authorisation assessment date range must end on or after it starts.",
            )
    for label, value in (
        ("operator_authorisation_assessment_assessor_username_contains", operator_authorisation_assessment_assessor_username_contains),
        ("supervisor_authorisation_assessment_assessor_username_contains", supervisor_authorisation_assessment_assessor_username_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_assessor_username_contains is not None:
        operator_authorisation_assessment_assessor_username_contains = operator_authorisation_assessment_assessor_username_contains.strip()
    if supervisor_authorisation_assessment_assessor_username_contains is not None:
        supervisor_authorisation_assessment_assessor_username_contains = supervisor_authorisation_assessment_assessor_username_contains.strip()
    for label, assessor_user_id in (
        ("operator_authorisation_assessment_assessor_user_id", operator_authorisation_assessment_assessor_user_id),
        ("supervisor_authorisation_assessment_assessor_user_id", supervisor_authorisation_assessment_assessor_user_id),
    ):
        if assessor_user_id is not None and db.scalar(select(CompanyMembership.id).where(
            CompanyMembership.user_id == assessor_user_id,
            CompanyMembership.company_id == company_id,
        )) is None:
            raise HTTPException(status_code=404, detail=f"The {label} user was not found in this company.")
    for label, assessment_id in (
        ("operator_authorisation_assessment_id", operator_authorisation_assessment_id),
        ("supervisor_authorisation_assessment_id", supervisor_authorisation_assessment_id),
    ):
        if assessment_id is not None and db.scalar(select(EmployeeCompetencyAssessment.id).where(
            EmployeeCompetencyAssessment.id == assessment_id,
            EmployeeCompetencyAssessment.company_id == company_id,
        )) is None:
            raise HTTPException(status_code=404, detail=f"The {label} assessment was not found.")
    for label, previous_assessment_id in (
        ("operator_authorisation_assessment_previous_assessment_id", operator_authorisation_assessment_previous_assessment_id),
        ("supervisor_authorisation_assessment_previous_assessment_id", supervisor_authorisation_assessment_previous_assessment_id),
    ):
        if previous_assessment_id is not None and db.scalar(select(EmployeeCompetencyAssessment.id).where(
            EmployeeCompetencyAssessment.id == previous_assessment_id,
            EmployeeCompetencyAssessment.company_id == company_id,
        )) is None:
            raise HTTPException(status_code=404, detail=f"The {label} assessment was not found.")
    for label, competency_definition_id in (
        ("operator_authorisation_assessment_competency_definition_id", operator_authorisation_assessment_competency_definition_id),
        ("supervisor_authorisation_assessment_competency_definition_id", supervisor_authorisation_assessment_competency_definition_id),
    ):
        if competency_definition_id is not None and db.scalar(select(CompetencyDefinition.id).where(
            CompetencyDefinition.id == competency_definition_id,
            CompetencyDefinition.company_id == company_id,
        )) is None:
            raise HTTPException(status_code=404, detail=f"The {label} competency definition was not found.")
    for label, value in (
        ("operator_authorisation_assessment_competency_definition_code", operator_authorisation_assessment_competency_definition_code),
        ("supervisor_authorisation_assessment_competency_definition_code", supervisor_authorisation_assessment_competency_definition_code),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_competency_definition_code is not None:
        operator_authorisation_assessment_competency_definition_code = operator_authorisation_assessment_competency_definition_code.strip()
    if supervisor_authorisation_assessment_competency_definition_code is not None:
        supervisor_authorisation_assessment_competency_definition_code = supervisor_authorisation_assessment_competency_definition_code.strip()
    for label, value in (
        ("operator_authorisation_assessment_competency_category_code", operator_authorisation_assessment_competency_category_code),
        ("supervisor_authorisation_assessment_competency_category_code", supervisor_authorisation_assessment_competency_category_code),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_competency_category_code is not None:
        operator_authorisation_assessment_competency_category_code = operator_authorisation_assessment_competency_category_code.strip().upper()
    if supervisor_authorisation_assessment_competency_category_code is not None:
        supervisor_authorisation_assessment_competency_category_code = supervisor_authorisation_assessment_competency_category_code.strip().upper()
    for label, value in (
        ("operator_authorisation_assessment_competency_definition_name_contains", operator_authorisation_assessment_competency_definition_name_contains),
        ("supervisor_authorisation_assessment_competency_definition_name_contains", supervisor_authorisation_assessment_competency_definition_name_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_competency_definition_name_contains is not None:
        operator_authorisation_assessment_competency_definition_name_contains = operator_authorisation_assessment_competency_definition_name_contains.strip()
    if supervisor_authorisation_assessment_competency_definition_name_contains is not None:
        supervisor_authorisation_assessment_competency_definition_name_contains = supervisor_authorisation_assessment_competency_definition_name_contains.strip()
    for label, value in (
        ("operator_authorisation_assessment_competency_definition_description_contains", operator_authorisation_assessment_competency_definition_description_contains),
        ("supervisor_authorisation_assessment_competency_definition_description_contains", supervisor_authorisation_assessment_competency_definition_description_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_competency_definition_description_contains is not None:
        operator_authorisation_assessment_competency_definition_description_contains = operator_authorisation_assessment_competency_definition_description_contains.strip()
    if supervisor_authorisation_assessment_competency_definition_description_contains is not None:
        supervisor_authorisation_assessment_competency_definition_description_contains = supervisor_authorisation_assessment_competency_definition_description_contains.strip()
    for label, value in (
        ("operator_authorisation_assessment_findings_contains", operator_authorisation_assessment_findings_contains),
        ("supervisor_authorisation_assessment_findings_contains", supervisor_authorisation_assessment_findings_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_findings_contains is not None:
        operator_authorisation_assessment_findings_contains = operator_authorisation_assessment_findings_contains.strip()
    if supervisor_authorisation_assessment_findings_contains is not None:
        supervisor_authorisation_assessment_findings_contains = supervisor_authorisation_assessment_findings_contains.strip()
    for label, value in (
        ("operator_authorisation_assessment_observed_conditions_contains", operator_authorisation_assessment_observed_conditions_contains),
        ("supervisor_authorisation_assessment_observed_conditions_contains", supervisor_authorisation_assessment_observed_conditions_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_observed_conditions_contains is not None:
        operator_authorisation_assessment_observed_conditions_contains = operator_authorisation_assessment_observed_conditions_contains.strip()
    if supervisor_authorisation_assessment_observed_conditions_contains is not None:
        supervisor_authorisation_assessment_observed_conditions_contains = supervisor_authorisation_assessment_observed_conditions_contains.strip()
    for label, value in (
        ("operator_authorisation_assessment_observed_conditions_contains", operator_authorisation_assessment_observed_conditions_contains),
        ("supervisor_authorisation_assessment_observed_conditions_contains", supervisor_authorisation_assessment_observed_conditions_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_observed_conditions_contains is not None:
        operator_authorisation_assessment_observed_conditions_contains = operator_authorisation_assessment_observed_conditions_contains.strip()
    if supervisor_authorisation_assessment_observed_conditions_contains is not None:
        supervisor_authorisation_assessment_observed_conditions_contains = supervisor_authorisation_assessment_observed_conditions_contains.strip()
    for label, value in (
        ("operator_authorisation_assessment_limitations_contains", operator_authorisation_assessment_limitations_contains),
        ("supervisor_authorisation_assessment_limitations_contains", supervisor_authorisation_assessment_limitations_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_limitations_contains is not None:
        operator_authorisation_assessment_limitations_contains = operator_authorisation_assessment_limitations_contains.strip()
    if supervisor_authorisation_assessment_limitations_contains is not None:
        supervisor_authorisation_assessment_limitations_contains = supervisor_authorisation_assessment_limitations_contains.strip()
    for label, value in (
        ("operator_authorisation_assessment_recommended_development_contains", operator_authorisation_assessment_recommended_development_contains),
        ("supervisor_authorisation_assessment_recommended_development_contains", supervisor_authorisation_assessment_recommended_development_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_recommended_development_contains is not None:
        operator_authorisation_assessment_recommended_development_contains = operator_authorisation_assessment_recommended_development_contains.strip()
    if supervisor_authorisation_assessment_recommended_development_contains is not None:
        supervisor_authorisation_assessment_recommended_development_contains = supervisor_authorisation_assessment_recommended_development_contains.strip()
    for label, value in (
        ("operator_authorisation_assessment_follow_up_action_contains", operator_authorisation_assessment_follow_up_action_contains),
        ("supervisor_authorisation_assessment_follow_up_action_contains", supervisor_authorisation_assessment_follow_up_action_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_follow_up_action_contains is not None:
        operator_authorisation_assessment_follow_up_action_contains = operator_authorisation_assessment_follow_up_action_contains.strip()
    if supervisor_authorisation_assessment_follow_up_action_contains is not None:
        supervisor_authorisation_assessment_follow_up_action_contains = supervisor_authorisation_assessment_follow_up_action_contains.strip()
    for label, value in (
        ("operator_authorisation_assessment_evidence_summary_contains", operator_authorisation_assessment_evidence_summary_contains),
        ("supervisor_authorisation_assessment_evidence_summary_contains", supervisor_authorisation_assessment_evidence_summary_contains),
    ):
        if value is not None and not value.strip():
            raise HTTPException(status_code=422, detail=f"The {label} filter must contain non-whitespace text.")
    if operator_authorisation_assessment_evidence_summary_contains is not None:
        operator_authorisation_assessment_evidence_summary_contains = operator_authorisation_assessment_evidence_summary_contains.strip()
    if supervisor_authorisation_assessment_evidence_summary_contains is not None:
        supervisor_authorisation_assessment_evidence_summary_contains = supervisor_authorisation_assessment_evidence_summary_contains.strip()
    for label, site_id in (("operator_authorisation_site_id", operator_authorisation_site_id), ("supervisor_authorisation_site_id", supervisor_authorisation_site_id)):
        if site_id is not None and db.scalar(select(Site.id).where(Site.id == site_id, Site.company_id == company_id)) is None:
            raise HTTPException(status_code=404, detail=f"The {label} site was not found.")
    for label, project_id in (("operator_authorisation_project_id", operator_authorisation_project_id), ("supervisor_authorisation_project_id", supervisor_authorisation_project_id)):
        if project_id is not None and db.scalar(select(Project.id).where(Project.id == project_id, Project.company_id == company_id)) is None:
            raise HTTPException(status_code=404, detail=f"The {label} project was not found.")
    if machinery_type_id is not None:
        type_exists = db.scalar(select(MachineryType.id).where(
            MachineryType.id == machinery_type_id,
            MachineryType.company_id == company_id,
        ))
        if type_exists is None:
            raise HTTPException(status_code=404, detail="Machinery type not found.")
    if as_of is not None and (from_at is not None or to_at is not None):
        raise HTTPException(status_code=422, detail="Use either as_of or a date range, not both.")
    for label, value in (("as_of", as_of), ("from_at", from_at), ("to_at", to_at)):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"The operator assignment {label} timestamp must include a timezone.")
    if from_at is not None and to_at is not None and from_at >= to_at:
        raise HTTPException(status_code=422, detail="The operator assignment date range must end after it starts.")

    stmt = select(MachineryOperatorAssignment).where(
        MachineryOperatorAssignment.company_id == company_id,
    )
    if assigned_by_user_id is not None:
        stmt = stmt.where(MachineryOperatorAssignment.assigned_by_user_id == assigned_by_user_id)
    if assigned_by_username_contains is not None:
        creator_user_ids = select(CompanyMembership.user_id).join(
            User, User.id == CompanyMembership.user_id
        ).where(
            CompanyMembership.company_id == company_id,
            func.lower(User.username).contains(assigned_by_username_contains.lower()),
        )
        stmt = stmt.where(MachineryOperatorAssignment.assigned_by_user_id.in_(creator_user_ids))
    if assigned_by_user_is_active is not None or assigned_by_membership_is_active is not None:
        creator_status_query = select(CompanyMembership.user_id).join(
            User, User.id == CompanyMembership.user_id
        ).where(CompanyMembership.company_id == company_id)
        if assigned_by_user_is_active is not None:
            creator_status_query = creator_status_query.where(User.is_active.is_(assigned_by_user_is_active))
        if assigned_by_membership_is_active is not None:
            creator_status_query = creator_status_query.where(CompanyMembership.is_active.is_(assigned_by_membership_is_active))
        stmt = stmt.where(MachineryOperatorAssignment.assigned_by_user_id.in_(creator_status_query))
    if created_on_or_after is not None:
        stmt = stmt.where(MachineryOperatorAssignment.created_at >= datetime.combine(created_on_or_after, time.min, tzinfo=timezone.utc))
    if created_on_or_before is not None:
        stmt = stmt.where(MachineryOperatorAssignment.created_at < datetime.combine(created_on_or_before + timedelta(days=1), time.min, tzinfo=timezone.utc))
    if has_end_at is not None:
        stmt = stmt.where(
            MachineryOperatorAssignment.end_at.is_not(None)
            if has_end_at else MachineryOperatorAssignment.end_at.is_(None)
        )
    if has_supervisor is not None:
        stmt = stmt.where(
            MachineryOperatorAssignment.supervisor_employee_id.is_not(None)
            if has_supervisor else MachineryOperatorAssignment.supervisor_employee_id.is_(None)
        )
    if has_supervisor_authorisation is not None:
        stmt = stmt.where(
            MachineryOperatorAssignment.supervisor_authorisation_id.is_not(None)
            if has_supervisor_authorisation else MachineryOperatorAssignment.supervisor_authorisation_id.is_(None)
        )
    if ended_on_or_after is not None:
        stmt = stmt.where(
            MachineryOperatorAssignment.end_at >= datetime.combine(ended_on_or_after, time.min, tzinfo=timezone.utc)
        )
    if ended_on_or_before is not None:
        stmt = stmt.where(
            MachineryOperatorAssignment.end_at < datetime.combine(ended_on_or_before + timedelta(days=1), time.min, tzinfo=timezone.utc)
        )

    for grant_column, review_is_overdue in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_review_is_overdue),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_review_is_overdue),
    ):
        if review_is_overdue is not None:
            review_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                (
                    EmployeeCompetencyAssessment.next_review_date < date.today()
                    if review_is_overdue
                    else (
                        EmployeeCompetencyAssessment.next_review_date.is_(None)
                        | (EmployeeCompetencyAssessment.next_review_date >= date.today())
                    )
                ),
            )
            stmt = stmt.where(grant_column.in_(review_query))
    if employee_id is not None:
        stmt = stmt.where(MachineryOperatorAssignment.employee_id == employee_id)
    if supervisor_employee_id is not None:
        stmt = stmt.where(
            MachineryOperatorAssignment.supervisor_employee_id == supervisor_employee_id
        )
    if machinery_asset_id is not None:
        stmt = stmt.where(MachineryOperatorAssignment.machinery_asset_id == machinery_asset_id)
    if operator_is_active is not None:
        stmt = stmt.where(MachineryOperatorAssignment.employee_id.in_(
            select(Employee.id).where(
                Employee.company_id == company_id,
                Employee.is_active.is_(operator_is_active),
            )
        ))
    if supervisor_is_active is not None:
        stmt = stmt.where(MachineryOperatorAssignment.supervisor_employee_id.in_(
            select(Employee.id).where(
                Employee.company_id == company_id,
                Employee.is_active.is_(supervisor_is_active),
            )
        ))
    if authorisation_id is not None:
        stmt = stmt.where(MachineryOperatorAssignment.authorisation_id == authorisation_id)
    if supervisor_authorisation_id is not None:
        stmt = stmt.where(
            MachineryOperatorAssignment.supervisor_authorisation_id == supervisor_authorisation_id
        )
    if operator_authorisation_definition_id is not None:
        stmt = stmt.where(MachineryOperatorAssignment.authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.authorisation_definition_id == operator_authorisation_definition_id,
            )
        ))
    if supervisor_authorisation_definition_id is not None:
        stmt = stmt.where(MachineryOperatorAssignment.supervisor_authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.authorisation_definition_id == supervisor_authorisation_definition_id,
            )
        ))
    for grant_column, assessment_id in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_id),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_id),
    ):
        if assessment_id is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeOperationalAuthorisation.supporting_assessment_id == assessment_id,
                )
            ))
    for grant_column, previous_assessment_id in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_previous_assessment_id),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_previous_assessment_id),
    ):
        if previous_assessment_id is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.previous_assessment_id == previous_assessment_id,
                )
            ))
    for grant_column, has_previous_assessment in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_has_previous_assessment),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_has_previous_assessment),
    ):
        if has_previous_assessment is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeCompetencyAssessment.previous_assessment_id.is_not(None)
                if has_previous_assessment else EmployeeCompetencyAssessment.previous_assessment_id.is_(None),
            )
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, competency_definition_id in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_competency_definition_id),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_competency_definition_id),
    ):
        if competency_definition_id is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.competency_definition_id == competency_definition_id,
                )
            ))
    for grant_column, competency_definition_code in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_competency_definition_code),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_competency_definition_code),
    ):
        if competency_definition_code is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).join(
                    CompetencyDefinition,
                    and_(
                        CompetencyDefinition.id == EmployeeCompetencyAssessment.competency_definition_id,
                        CompetencyDefinition.company_id == EmployeeCompetencyAssessment.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    CompetencyDefinition.code == competency_definition_code,
                )
            ))
    for grant_column, competency_category_code in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_competency_category_code),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_competency_category_code),
    ):
        if competency_category_code is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).join(
                    CompetencyDefinition,
                    and_(
                        CompetencyDefinition.id == EmployeeCompetencyAssessment.competency_definition_id,
                        CompetencyDefinition.company_id == EmployeeCompetencyAssessment.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    func.upper(CompetencyDefinition.category_code) == competency_category_code,
                )
            ))
    for grant_column, competency_definition_description in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_competency_definition_description_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_competency_definition_description_contains),
    ):
        if competency_definition_description is not None:
            escaped_description = competency_definition_description.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).join(
                    CompetencyDefinition,
                    and_(
                        CompetencyDefinition.id == EmployeeCompetencyAssessment.competency_definition_id,
                        CompetencyDefinition.company_id == EmployeeCompetencyAssessment.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    CompetencyDefinition.description.ilike(f"%{escaped_description}%", escape="\\")
                )
            ))
    for grant_column, competency_definition_name in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_competency_definition_name_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_competency_definition_name_contains),
    ):
        if competency_definition_name is not None:
            escaped_name = competency_definition_name.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).join(
                    CompetencyDefinition,
                    and_(
                        CompetencyDefinition.id == EmployeeCompetencyAssessment.competency_definition_id,
                        CompetencyDefinition.company_id == EmployeeCompetencyAssessment.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    CompetencyDefinition.name.ilike(f"%{escaped_name}%", escape="\\"),
                )
            ))
    for grant_column, competency_definition_is_active in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_competency_definition_is_active),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_competency_definition_is_active),
    ):
        if competency_definition_is_active is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).join(
                    CompetencyDefinition,
                    and_(
                        CompetencyDefinition.id == EmployeeCompetencyAssessment.competency_definition_id,
                        CompetencyDefinition.company_id == EmployeeCompetencyAssessment.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    CompetencyDefinition.is_active.is_(competency_definition_is_active),
                )
            ))
    for grant_column, assessment_findings in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_findings_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_findings_contains),
    ):
        if assessment_findings is not None:
            escaped_findings = assessment_findings.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.findings.ilike(f"%{escaped_findings}%", escape="\\"),
                )
            ))
    for grant_column, observed_conditions in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_observed_conditions_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_observed_conditions_contains),
    ):
        if observed_conditions is not None:
            escaped_conditions = observed_conditions.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.observed_conditions.ilike(f"%{escaped_conditions}%", escape="\\"),
                )
            ))
    for grant_column, assessment_limitations in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_limitations_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_limitations_contains),
    ):
        if assessment_limitations is not None:
            escaped_limitations = assessment_limitations.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.limitations.ilike(f"%{escaped_limitations}%", escape="\\"),
                )
            ))
    for grant_column, assessment_recommended_development in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_recommended_development_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_recommended_development_contains),
    ):
        if assessment_recommended_development is not None:
            escaped_development = assessment_recommended_development.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.recommended_development.ilike(f"%{escaped_development}%", escape="\\") ,
                )
            ))
    for grant_column, assessment_follow_up_action in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_follow_up_action_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_follow_up_action_contains),
    ):
        if assessment_follow_up_action is not None:
            escaped_follow_up_action = assessment_follow_up_action.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.follow_up_action.ilike(f"%{escaped_follow_up_action}%", escape="\\") ,
                )
            ))
    for grant_column, assessment_evidence_summary in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_evidence_summary_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_evidence_summary_contains),
    ):
        if assessment_evidence_summary is not None:
            escaped_evidence_summary = assessment_evidence_summary.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.evidence_summary.ilike(f"%{escaped_evidence_summary}%", escape="\\") ,
                )
            ))
    for grant_column, assessor_user_id in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_assessor_user_id),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_assessor_user_id),
    ):
        if assessor_user_id is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.assessed_by_user_id == assessor_user_id,
                )
            ))
    for grant_column, username in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_assessor_username_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_assessor_username_contains),
    ):
        if username is not None:
            escaped_username = username.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).join(
                    User, User.id == EmployeeCompetencyAssessment.assessed_by_user_id,
                ).join(
                    CompanyMembership,
                    and_(
                        CompanyMembership.user_id == User.id,
                        CompanyMembership.company_id == EmployeeCompetencyAssessment.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    User.username.ilike(f"%{escaped_username}%", escape="\\"),
                )
            ))
    for grant_column, assessor_is_active in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_assessor_is_active),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_assessor_is_active),
    ):
        if assessor_is_active is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).join(
                    User, User.id == EmployeeCompetencyAssessment.assessed_by_user_id,
                ).join(
                    CompanyMembership,
                    and_(
                        CompanyMembership.user_id == User.id,
                        CompanyMembership.company_id == EmployeeCompetencyAssessment.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    User.is_active.is_(assessor_is_active),
                )
            ))
    for grant_column, assessor_membership_is_active in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_assessor_membership_is_active),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_assessor_membership_is_active),
    ):
        if assessor_membership_is_active is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).join(
                    CompanyMembership,
                    and_(
                        CompanyMembership.user_id == EmployeeCompetencyAssessment.assessed_by_user_id,
                        CompanyMembership.company_id == EmployeeCompetencyAssessment.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    CompanyMembership.is_active.is_(assessor_membership_is_active),
                )
            ))

    for grant_column, assessment_outcome in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_outcome),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_outcome),
    ):
        if assessment_outcome is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.outcome == assessment_outcome,
                )
            ))
    for grant_column, assessment_method in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_method),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_method),
    ):
        if assessment_method is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeCompetencyAssessment.assessment_method == assessment_method,
                )
            ))
    for grant_column, assessment_level in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_level),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_level),
    ):
        if assessment_level is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).join(
                    EmployeeCompetencyAssessment,
                    and_(
                        EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                        EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                    ),
                ).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    func.upper(EmployeeCompetencyAssessment.assessed_level) == assessment_level,
                )
            ))
    for grant_column, lower_date, upper_date in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_assessed_on_or_after, operator_authorisation_assessment_assessed_on_or_before),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_assessed_on_or_after, supervisor_authorisation_assessment_assessed_on_or_before),
    ):
        if lower_date is not None or upper_date is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(EmployeeOperationalAuthorisation.company_id == company_id)
            if lower_date is not None:
                lower_bound = datetime.combine(lower_date, time.min, tzinfo=timezone.utc)
                assessment_query = assessment_query.where(EmployeeCompetencyAssessment.assessed_at >= lower_bound)
            if upper_date is not None:
                upper_bound = datetime.combine(upper_date + timedelta(days=1), time.min, tzinfo=timezone.utc)
                assessment_query = assessment_query.where(EmployeeCompetencyAssessment.assessed_at < upper_bound)
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, lower_date, upper_date in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_review_on_or_after, operator_authorisation_assessment_review_on_or_before),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_review_on_or_after, supervisor_authorisation_assessment_review_on_or_before),
    ):
        if lower_date is not None or upper_date is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(EmployeeOperationalAuthorisation.company_id == company_id)
            if lower_date is not None:
                assessment_query = assessment_query.where(
                    EmployeeCompetencyAssessment.next_review_date >= lower_date
                )
            if upper_date is not None:
                assessment_query = assessment_query.where(
                    EmployeeCompetencyAssessment.next_review_date <= upper_date
                )
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, has_next_review_date in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_has_next_review_date),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_has_next_review_date),
    ):
        if has_next_review_date is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeCompetencyAssessment.next_review_date.is_not(None)
                if has_next_review_date else EmployeeCompetencyAssessment.next_review_date.is_(None),
            )
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, has_follow_up_action in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_has_follow_up_action),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_has_follow_up_action),
    ):
        if has_follow_up_action is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeCompetencyAssessment.follow_up_action.is_not(None)
                if has_follow_up_action else EmployeeCompetencyAssessment.follow_up_action.is_(None),
            )
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, has_limitations in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_has_limitations),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_has_limitations),
    ):
        if has_limitations is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeCompetencyAssessment.limitations.is_not(None)
                if has_limitations else EmployeeCompetencyAssessment.limitations.is_(None),
            )
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, has_evidence_summary in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_has_evidence_summary),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_has_evidence_summary),
    ):
        if has_evidence_summary is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeCompetencyAssessment.evidence_summary.is_not(None)
                if has_evidence_summary else EmployeeCompetencyAssessment.evidence_summary.is_(None),
            )
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, has_recommended_development in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_has_recommended_development),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_has_recommended_development),
    ):
        if has_recommended_development is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeCompetencyAssessment.recommended_development.is_not(None)
                if has_recommended_development else EmployeeCompetencyAssessment.recommended_development.is_(None),
            )
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, has_observed_conditions in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_has_observed_conditions),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_has_observed_conditions),
    ):
        if has_observed_conditions is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeCompetencyAssessment.observed_conditions.is_not(None)
                if has_observed_conditions else EmployeeCompetencyAssessment.observed_conditions.is_(None),
            )
            stmt = stmt.where(grant_column.in_(assessment_query))
    for grant_column, has_findings in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_assessment_has_findings),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_assessment_has_findings),
    ):
        if has_findings is not None:
            assessment_query = select(EmployeeOperationalAuthorisation.id).join(
                EmployeeCompetencyAssessment,
                and_(
                    EmployeeCompetencyAssessment.id == EmployeeOperationalAuthorisation.supporting_assessment_id,
                    EmployeeCompetencyAssessment.company_id == EmployeeOperationalAuthorisation.company_id,
                ),
            ).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                func.length(func.trim(EmployeeCompetencyAssessment.findings)) > 0,
            )
            stmt = stmt.where(
                grant_column.in_(assessment_query) if has_findings
                else grant_column.not_in(assessment_query)
            )
    if operator_authorisation_level is not None:
        stmt = stmt.where(MachineryOperatorAssignment.authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.authorisation_level == operator_authorisation_level,
            )
        ))
    if supervisor_authorisation_level is not None:
        stmt = stmt.where(MachineryOperatorAssignment.supervisor_authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.authorisation_level == supervisor_authorisation_level,
            )
        ))
    if operator_authorisation_status is not None:
        stmt = stmt.where(MachineryOperatorAssignment.authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.status == operator_authorisation_status,
            )
        ))
    if supervisor_authorisation_status is not None:
        stmt = stmt.where(MachineryOperatorAssignment.supervisor_authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.status == supervisor_authorisation_status,
            )
        ))
    for label, lower, upper in (
        ("operator", operator_authorisation_expires_on_or_after, operator_authorisation_expires_on_or_before),
        ("supervisor", supervisor_authorisation_expires_on_or_after, supervisor_authorisation_expires_on_or_before),
    ):
        if lower is not None and upper is not None and lower > upper:
            raise HTTPException(status_code=422, detail=f"{label.capitalize()} authorisation expiry date range is reversed.")
    if operator_authorisation_expires_on_or_after is not None:
        stmt = stmt.where(MachineryOperatorAssignment.authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.expiry_date.is_not(None),
                EmployeeOperationalAuthorisation.expiry_date >= operator_authorisation_expires_on_or_after,
            )
        ))
    if supervisor_authorisation_expires_on_or_after is not None:
        stmt = stmt.where(MachineryOperatorAssignment.supervisor_authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.expiry_date.is_not(None),
                EmployeeOperationalAuthorisation.expiry_date >= supervisor_authorisation_expires_on_or_after,
            )
        ))
    for label, lower, upper in (
        ("operator", operator_authorisation_granted_on_or_after, operator_authorisation_granted_on_or_before),
        ("supervisor", supervisor_authorisation_granted_on_or_after, supervisor_authorisation_granted_on_or_before),
    ):
        if lower is not None and upper is not None and lower > upper:
            raise HTTPException(status_code=422, detail=f"{label.capitalize()} authorisation grant date range is reversed.")
    for grant_column, lower, upper in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_granted_on_or_after, operator_authorisation_granted_on_or_before),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_granted_on_or_after, supervisor_authorisation_granted_on_or_before),
    ):
        if lower is not None or upper is not None:
            grant_created_predicates = [EmployeeOperationalAuthorisation.company_id == company_id]
            if lower is not None:
                grant_created_predicates.append(
                    EmployeeOperationalAuthorisation.created_at >= datetime.combine(lower, time.min, tzinfo=timezone.utc)
                )
            if upper is not None:
                grant_created_predicates.append(
                    EmployeeOperationalAuthorisation.created_at < datetime.combine(upper + timedelta(days=1), time.min, tzinfo=timezone.utc)
                )
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(*grant_created_predicates)
            ))
    for grant_column, grantor_user_id in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_granted_by_user_id),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_granted_by_user_id),
    ):
        if grantor_user_id is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeOperationalAuthorisation.granted_by_user_id == grantor_user_id,
                )
            ))
    if operator_authorisation_expires_on_or_before is not None:
        stmt = stmt.where(MachineryOperatorAssignment.authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.expiry_date.is_not(None),
                EmployeeOperationalAuthorisation.expiry_date <= operator_authorisation_expires_on_or_before,
            )
        ))
    if supervisor_authorisation_expires_on_or_before is not None:
        stmt = stmt.where(MachineryOperatorAssignment.supervisor_authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                EmployeeOperationalAuthorisation.expiry_date.is_not(None),
                EmployeeOperationalAuthorisation.expiry_date <= supervisor_authorisation_expires_on_or_before,
            )
        ))
    if operator_authorisation_has_expiry is not None:
        expiry_predicate = (
            EmployeeOperationalAuthorisation.expiry_date.is_not(None)
            if operator_authorisation_has_expiry
            else EmployeeOperationalAuthorisation.expiry_date.is_(None)
        )
        stmt = stmt.where(MachineryOperatorAssignment.authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                expiry_predicate,
            )
        ))
    if supervisor_authorisation_has_expiry is not None:
        expiry_predicate = (
            EmployeeOperationalAuthorisation.expiry_date.is_not(None)
            if supervisor_authorisation_has_expiry
            else EmployeeOperationalAuthorisation.expiry_date.is_(None)
        )
        stmt = stmt.where(MachineryOperatorAssignment.supervisor_authorisation_id.in_(
            select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                expiry_predicate,
            )
        ))
    for grant_column, is_expired in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_is_expired),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_is_expired),
    ):
        if is_expired is not None:
            expiry_predicate = (
                EmployeeOperationalAuthorisation.expiry_date < date.today()
                if is_expired
                else or_(
                    EmployeeOperationalAuthorisation.expiry_date.is_(None),
                    EmployeeOperationalAuthorisation.expiry_date >= date.today(),
                )
            )
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    expiry_predicate,
                )
            ))
    for grant_column, threshold, comparison in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_effective_on_or_after, "after"),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_effective_on_or_after, "after"),
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_effective_on_or_before, "before"),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_effective_on_or_before, "before"),
    ):
        if threshold is not None:
            date_predicate = (
                EmployeeOperationalAuthorisation.effective_start_date >= threshold
                if comparison == "after"
                else EmployeeOperationalAuthorisation.effective_start_date <= threshold
            )
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    date_predicate,
                )
            ))
    for grant_column, scope_type in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_scope_type),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_scope_type),
    ):
        if scope_type is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeOperationalAuthorisation.scope_type == scope_type,
                )
            ))
    for grant_column, site_id in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_site_id),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_site_id),
    ):
        if site_id is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeOperationalAuthorisation.site_id == site_id,
                )
            ))
    for grant_column, project_id in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_project_id),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_project_id),
    ):
        if project_id is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeOperationalAuthorisation.project_id == project_id,
                )
            ))
    for grant_column, scope_code in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_scope_code),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_scope_code),
    ):
        if scope_code is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeOperationalAuthorisation.scope_code == scope_code,
                )
            ))
    for grant_column, scope_code in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_scope_code),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_scope_code),
    ):
        if scope_code is not None:
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeOperationalAuthorisation.scope_code == scope_code,
                )
            ))
    for grant_column, value in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_reason_contains),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_reason_contains),
    ):
        if value is not None:
            escaped_value = value.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    EmployeeOperationalAuthorisation.grant_reason.ilike(
                        f"%{escaped_value}%", escape="\\"
                    ),
                )
            ))
    for grant_column, has_grant_reason in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_has_grant_reason),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_has_grant_reason),
    ):
        if has_grant_reason is not None:
            grant_reason_query = select(EmployeeOperationalAuthorisation.id).where(
                EmployeeOperationalAuthorisation.company_id == company_id,
                func.length(func.trim(EmployeeOperationalAuthorisation.grant_reason)) > 0
                if has_grant_reason
                else (
                    EmployeeOperationalAuthorisation.grant_reason.is_(None)
                    | (func.length(func.trim(EmployeeOperationalAuthorisation.grant_reason)) == 0)
                ),
            )
            stmt = stmt.where(grant_column.in_(grant_reason_query))
    for grant_column, value, text_column in (
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_conditions_contains, EmployeeOperationalAuthorisation.conditions),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_conditions_contains, EmployeeOperationalAuthorisation.conditions),
        (MachineryOperatorAssignment.authorisation_id, operator_authorisation_restrictions_contains, EmployeeOperationalAuthorisation.restrictions),
        (MachineryOperatorAssignment.supervisor_authorisation_id, supervisor_authorisation_restrictions_contains, EmployeeOperationalAuthorisation.restrictions),
    ):
        if value is not None:
            escaped_value = value.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(grant_column.in_(
                select(EmployeeOperationalAuthorisation.id).where(
                    EmployeeOperationalAuthorisation.company_id == company_id,
                    text_column.ilike(f"%{escaped_value}%", escape="\\")
                )
            ))
    if asset_lifecycle_status is not None:
        stmt = stmt.where(MachineryOperatorAssignment.machinery_asset_id.in_(
            select(MachineryAsset.id).where(
                MachineryAsset.company_id == company_id,
                MachineryAsset.lifecycle_status == asset_lifecycle_status,
            )
        ))
    if machinery_type_id is not None:
        stmt = stmt.where(MachineryOperatorAssignment.machinery_asset_id.in_(
            select(MachineryAsset.id).where(
                MachineryAsset.company_id == company_id,
                MachineryAsset.machinery_type_id == machinery_type_id,
            )
        ))
    if assignment_type is not None:
        stmt = stmt.where(MachineryOperatorAssignment.assignment_type == assignment_type)
    if not include_history:
        if as_of is not None:
            stmt = stmt.where(
                MachineryOperatorAssignment.start_at <= as_of,
                (MachineryOperatorAssignment.end_at.is_(None))
                | (MachineryOperatorAssignment.end_at > as_of),
            )
        elif from_at is not None or to_at is not None:
            if to_at is not None:
                stmt = stmt.where(MachineryOperatorAssignment.start_at < to_at)
            if from_at is not None:
                stmt = stmt.where(
                    (MachineryOperatorAssignment.end_at.is_(None))
                    | (MachineryOperatorAssignment.end_at > from_at)
                )
        else:
            target = datetime.now().astimezone()
            stmt = stmt.where(
                MachineryOperatorAssignment.start_at <= target,
                (MachineryOperatorAssignment.end_at.is_(None))
                | (MachineryOperatorAssignment.end_at > target),
            )
    return db.scalars(stmt.order_by(
        MachineryOperatorAssignment.start_at.desc(), MachineryOperatorAssignment.id
    ).offset(offset).limit(limit)).all()


@router.get(
    "/assets/{asset_id}/operator-assignments",
    response_model=list[MachineryOperatorAssignmentRead],
)
def list_machinery_operator_assignments(
    company_id: UUID,
    asset_id: UUID,
    include_history: bool = False,
    as_of: datetime | None = None,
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
    target = as_of or datetime.now().astimezone()
    if target.tzinfo is None or target.utcoffset() is None:
        raise HTTPException(status_code=422, detail="The operator assignment lookup timestamp must include a timezone.")
    stmt = select(MachineryOperatorAssignment).where(
        MachineryOperatorAssignment.company_id == company_id,
        MachineryOperatorAssignment.machinery_asset_id == asset_id,
    )
    if not include_history:
        stmt = stmt.where(
            MachineryOperatorAssignment.start_at <= target,
            (MachineryOperatorAssignment.end_at.is_(None))
            | (MachineryOperatorAssignment.end_at > target),
        )
    return db.scalars(stmt.order_by(
        MachineryOperatorAssignment.start_at.desc(), MachineryOperatorAssignment.id
    ).offset(offset).limit(limit)).all()


@router.post(
    "/assets/{asset_id}/operator-assignments",
    response_model=MachineryOperatorAssignmentRead,
    status_code=status.HTTP_201_CREATED,
)
def assign_machinery_operator(
    company_id: UUID,
    asset_id: UUID,
    payload: MachineryOperatorAssignmentCreate,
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
        raise HTTPException(status_code=409, detail="Only active machinery assets can receive operator assignments.")
    machinery_type = db.scalar(select(MachineryType).where(
        MachineryType.id == asset.machinery_type_id,
        MachineryType.company_id == company_id,
        MachineryType.is_active.is_(True),
    ))
    if machinery_type is None:
        raise HTTPException(status_code=409, detail="The machinery type is inactive or unavailable.")
    employee = db.scalar(select(Employee).where(
        Employee.id == payload.employee_id, Employee.company_id == company_id
    ).with_for_update())
    if employee is None:
        raise HTTPException(status_code=404, detail="Operator employee not found.")
    if not employee.is_active:
        raise HTTPException(status_code=409, detail="An inactive employee cannot be assigned as an operator.")
    _require_no_operator_safety_restrictions(
        db, company_id, employee.id, asset_id, machinery_type, payload.start_at, payload.end_at
    )
    current_location_event = db.scalar(
        select(MachineryLocationEvent).where(
            MachineryLocationEvent.company_id == company_id,
            MachineryLocationEvent.machinery_asset_id == asset_id,
            MachineryLocationEvent.effective_at <= payload.start_at,
        ).order_by(
            MachineryLocationEvent.effective_at.desc(),
            MachineryLocationEvent.id.desc(),
        ).limit(1)
    )
    if current_location_event is not None and current_location_event.to_location_id is not None:
        _require_no_location_safety_restriction(
            db, company_id, current_location_event.to_location_id, payload.start_at
        )
    valid_operator_grants = _valid_operator_authorisations(
        db, company_id, employee.id, machinery_type, payload.start_at, payload.end_at
    )
    if payload.authorisation_id is not None and not any(
        grant.id == payload.authorisation_id for grant in valid_operator_grants
    ):
        raise HTTPException(status_code=422, detail="The selected operator authorisation is not valid for this employee, machinery type and assignment period.")
    if payload.assignment_type in {"independent", "relief"} and machinery_type.requires_operator_authorisation:
        if not valid_operator_grants or payload.authorisation_id is None:
            raise HTTPException(status_code=409, detail="Independent and relief operators must have a selected current machinery-type authorisation.")
    if payload.assignment_type in {"supervised", "trainee"}:
        if payload.supervisor_employee_id == employee.id:
            raise HTTPException(status_code=409, detail="An operator cannot supervise their own machinery assignment.")
        supervisor = db.scalar(select(Employee).where(
            Employee.id == payload.supervisor_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if supervisor is None or not supervisor.is_active:
            raise HTTPException(status_code=409, detail="The nominated supervisor must be an active employee of this company.")
        _require_no_operator_safety_restrictions(
            db, company_id, supervisor.id, asset_id, machinery_type, payload.start_at, payload.end_at
        )
        supervisor_grants = _valid_operator_authorisations(
            db, company_id, supervisor.id, machinery_type, payload.start_at, payload.end_at
        )
        if not any(grant.id == payload.supervisor_authorisation_id for grant in supervisor_grants):
            raise HTTPException(status_code=409, detail="The nominated supervisor lacks a valid authorisation for this machinery type and period.")
    existing = db.scalars(select(MachineryOperatorAssignment).where(
        MachineryOperatorAssignment.company_id == company_id,
        MachineryOperatorAssignment.employee_id == employee.id,
    ).with_for_update()).all()
    for item in existing:
        overlaps = (item.end_at is None or item.end_at > payload.start_at) and (
            payload.end_at is None or item.start_at < payload.end_at
        )
        if overlaps:
            raise HTTPException(status_code=409, detail="This employee already has an overlapping machinery operator assignment.")
    assignment = MachineryOperatorAssignment(
        company_id=company_id, machinery_asset_id=asset_id,
        employee_id=employee.id, assignment_type=payload.assignment_type,
        supervisor_employee_id=payload.supervisor_employee_id,
        authorisation_id=payload.authorisation_id,
        supervisor_authorisation_id=payload.supervisor_authorisation_id,
        start_at=payload.start_at, end_at=payload.end_at,
        assigned_by_user_id=auth.user.id, notes=payload.notes,
    )
    db.add(assignment)
    try:
        db.flush()
        _audit(db, auth, request, company_id, "machinery_operator_assignment", assignment.id,
               "machinery_operator_assignment.created",
               {"asset_id": str(asset_id), "employee_id": str(employee.id),
                "assignment_type": assignment.assignment_type,
                "start_at": assignment.start_at.isoformat()})
        db.commit()
        db.refresh(assignment)
        return assignment
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The operator assignment conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/assets/{asset_id}/operator-assignments/{assignment_id}/end",
    response_model=MachineryOperatorAssignmentRead,
)
def end_machinery_operator_assignment(
    company_id: UUID,
    asset_id: UUID,
    assignment_id: UUID,
    payload: MachineryOperatorAssignmentEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    assignment = db.scalar(select(MachineryOperatorAssignment).where(
        MachineryOperatorAssignment.id == assignment_id,
        MachineryOperatorAssignment.company_id == company_id,
        MachineryOperatorAssignment.machinery_asset_id == asset_id,
    ).with_for_update())
    if assignment is None:
        raise HTTPException(status_code=404, detail="Machinery operator assignment not found.")
    if assignment.end_at is not None:
        raise HTTPException(status_code=409, detail="This operator assignment has already ended.")
    if payload.end_at <= assignment.start_at:
        raise HTTPException(status_code=422, detail="Assignment end must be later than its start.")
    assignment.end_at = payload.end_at
    try:
        db.flush()
        _audit(db, auth, request, company_id, "machinery_operator_assignment", assignment.id,
               "machinery_operator_assignment.ended", {"end_at": payload.end_at.isoformat()})
        db.commit()
        db.refresh(assignment)
        return assignment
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
    if payload.source == "telematics":
        raise HTTPException(
            status_code=409,
            detail="Telematics readings must be submitted through the telematics ingestion process.",
        )
    readings = db.scalars(
        select(MachineryMeterReading).where(
            MachineryMeterReading.company_id == company_id,
            MachineryMeterReading.machinery_asset_id == asset_id,
            MachineryMeterReading.meter_type == payload.meter_type,
        ).order_by(MachineryMeterReading.reading_at, MachineryMeterReading.id)
    ).all()
    corrections = db.scalars(
        select(MachineryMeterReadingCorrection).where(
            MachineryMeterReadingCorrection.company_id == company_id,
            MachineryMeterReadingCorrection.original_reading_id.in_([item.id for item in readings]),
        )
    ).all() if readings else []
    correction_by_reading = {item.original_reading_id: item for item in corrections}
    effective_readings = []
    for existing in readings:
        if existing.reading_at == payload.reading_at:
            raise HTTPException(status_code=409, detail="A meter reading already exists at this timestamp.")
        correction = correction_by_reading.get(existing.id)
        if correction is not None and correction.action == "voided":
            continue
        effective_value = (
            correction.corrected_value
            if correction is not None and correction.action == "corrected"
            else existing.reading_value
        )
        effective_readings.append((existing.reading_at, effective_value))
    for existing_at, effective_value in effective_readings:
        if existing_at < payload.reading_at and effective_value > payload.reading_value:
            raise HTTPException(status_code=422, detail="A meter reading cannot be lower than an earlier effective reading.")
        if existing_at > payload.reading_at and effective_value < payload.reading_value:
            raise HTTPException(status_code=422, detail="A backdated meter reading cannot exceed a later effective reading.")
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



@router.post(
    "/assets/{asset_id}/meter-readings/{reading_id}/correction",
    response_model=MachineryMeterReadingCorrectionRead,
    status_code=status.HTTP_201_CREATED,
)
def correct_machinery_meter_reading(
    company_id: UUID,
    asset_id: UUID,
    reading_id: UUID,
    payload: MachineryMeterReadingCorrectionCreate,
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
    reading = db.scalar(
        select(MachineryMeterReading).where(
            MachineryMeterReading.id == reading_id,
            MachineryMeterReading.company_id == company_id,
            MachineryMeterReading.machinery_asset_id == asset_id,
        ).with_for_update()
    )
    if reading is None:
        raise HTTPException(status_code=404, detail="Machinery meter reading not found.")
    existing_correction = db.scalar(
        select(MachineryMeterReadingCorrection).where(
            MachineryMeterReadingCorrection.company_id == company_id,
            MachineryMeterReadingCorrection.original_reading_id == reading_id,
        )
    )
    if existing_correction is not None:
        raise HTTPException(status_code=409, detail="This meter reading already has a correction or voiding record.")

    readings = db.scalars(
        select(MachineryMeterReading).where(
            MachineryMeterReading.company_id == company_id,
            MachineryMeterReading.machinery_asset_id == asset_id,
            MachineryMeterReading.meter_type == reading.meter_type,
        ).order_by(MachineryMeterReading.reading_at, MachineryMeterReading.id)
    ).all()
    corrections = db.scalars(
        select(MachineryMeterReadingCorrection).where(
            MachineryMeterReadingCorrection.company_id == company_id,
            MachineryMeterReadingCorrection.original_reading_id.in_([item.id for item in readings]),
        )
    ).all()
    correction_by_reading = {item.original_reading_id: item for item in corrections}
    effective = []
    for item in readings:
        correction = correction_by_reading.get(item.id)
        if item.id == reading_id:
            if payload.action == "voided":
                continue
            value = payload.corrected_value
        elif correction is not None:
            if correction.action == "voided":
                continue
            value = correction.corrected_value
        else:
            value = item.reading_value
        effective.append((item.reading_at, item.id, value))

    effective.sort(key=lambda item: (item[0], str(item[1])))
    previous_value = None
    previous_timestamp = None
    for timestamp, effective_id, value in effective:
        if previous_timestamp == timestamp:
            raise HTTPException(status_code=409, detail="Effective meter readings cannot share a timestamp.")
        if previous_value is not None and value < previous_value:
            raise HTTPException(status_code=422, detail="The correction would make meter readings decrease over time.")
        previous_timestamp = timestamp
        previous_value = value

    correction = MachineryMeterReadingCorrection(
        company_id=company_id,
        original_reading_id=reading_id,
        action=payload.action,
        corrected_value=payload.corrected_value,
        reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    db.add(correction)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "machinery_meter_reading_correction", correction.id,
            "machinery_meter_reading.corrected" if payload.action == "corrected" else "machinery_meter_reading.voided",
            {
                "asset_id": str(asset_id),
                "original_reading_id": str(reading_id),
                "action": payload.action,
                "corrected_value": str(payload.corrected_value) if payload.corrected_value is not None else None,
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(correction)
        return correction
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The meter reading already has a correction or conflicts with existing data.")
    except Exception:
        db.rollback()
        raise


@router.get(
    "/assets/{asset_id}/meter-reading-corrections",
    response_model=list[MachineryMeterReadingCorrectionRead],
)
def list_machinery_meter_reading_corrections(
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
        select(MachineryMeterReadingCorrection).where(
            MachineryMeterReadingCorrection.company_id == company_id,
            MachineryMeterReadingCorrection.original_reading_id.in_(
                select(MachineryMeterReading.id).where(
                    MachineryMeterReading.company_id == company_id,
                    MachineryMeterReading.machinery_asset_id == asset_id,
                )
            ),
        ).order_by(
            MachineryMeterReadingCorrection.created_at.desc(),
            MachineryMeterReadingCorrection.id.desc(),
        ).offset(offset).limit(limit)
    ).all()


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


@router.get(
    "/assets/{asset_id}/meter-readings/effective",
    response_model=list[MachineryMeterReadingEffectiveRead],
)
def list_effective_machinery_meter_readings(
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
    readings = db.scalars(
        statement.order_by(MachineryMeterReading.reading_at.desc(), MachineryMeterReading.id.desc())
    ).all()
    corrections = db.scalars(
        select(MachineryMeterReadingCorrection).where(
            MachineryMeterReadingCorrection.company_id == company_id,
            MachineryMeterReadingCorrection.original_reading_id.in_([item.id for item in readings]),
        )
    ).all() if readings else []
    correction_by_reading = {item.original_reading_id: item for item in corrections}

    projected = []
    for reading in readings:
        correction = correction_by_reading.get(reading.id)
        action = correction.action if correction is not None else "original"
        effective_value = (
            None if action == "voided"
            else correction.corrected_value if action == "corrected"
            else reading.reading_value
        )
        projected.append(MachineryMeterReadingEffectiveRead(
            id=reading.id,
            company_id=reading.company_id,
            machinery_asset_id=reading.machinery_asset_id,
            meter_type=reading.meter_type,
            original_value=reading.reading_value,
            effective_value=effective_value,
            unit=reading.unit,
            reading_at=reading.reading_at,
            source=reading.source,
            recorded_by_user_id=reading.recorded_by_user_id,
            notes=reading.notes,
            created_at=reading.created_at,
            correction_id=correction.id if correction is not None else None,
            correction_action=action,
            correction_reason=correction.reason if correction is not None else None,
            corrected_by_user_id=correction.recorded_by_user_id if correction is not None else None,
        ))
    return projected[offset:offset + limit]



@router.get(
    "/assets/{asset_id}/meter-usage/intervals",
    response_model=list[MachineryMeterUsageIntervalRead],
)
def list_machinery_meter_usage_intervals(
    company_id: UUID,
    asset_id: UUID,
    meter_type: str | None = Query(default=None, pattern="^(hour_meter|odometer|other)$"),
    from_date: date | None = None,
    to_date: date | None = None,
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
    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(status_code=422, detail="from_date cannot be later than to_date.")

    statement = select(MachineryMeterReading).where(
        MachineryMeterReading.company_id == company_id,
        MachineryMeterReading.machinery_asset_id == asset_id,
    )
    if meter_type is not None:
        statement = statement.where(MachineryMeterReading.meter_type == meter_type)
    readings = db.scalars(statement.order_by(
        MachineryMeterReading.meter_type,
        MachineryMeterReading.reading_at,
        MachineryMeterReading.id,
    )).all()
    corrections = db.scalars(select(MachineryMeterReadingCorrection).where(
        MachineryMeterReadingCorrection.company_id == company_id,
        MachineryMeterReadingCorrection.original_reading_id.in_([item.id for item in readings]),
    )).all() if readings else []
    correction_by_reading = {item.original_reading_id: item for item in corrections}

    previous_by_type = {}
    intervals = []
    for reading in readings:
        correction = correction_by_reading.get(reading.id)
        if correction is not None and correction.action == "voided":
            continue
        effective_value = (
            correction.corrected_value
            if correction is not None and correction.action == "corrected"
            else reading.reading_value
        )
        previous = previous_by_type.get(reading.meter_type)
        if previous is not None and reading.unit == previous["unit"]:
            in_range = (
                (from_date is None or reading.reading_at.date() >= from_date)
                and (to_date is None or reading.reading_at.date() <= to_date)
            )
            if in_range:
                intervals.append(MachineryMeterUsageIntervalRead(
                    meter_type=reading.meter_type,
                    previous_reading_id=previous["id"],
                    reading_id=reading.id,
                    interval_start_at=previous["reading_at"],
                    interval_end_at=reading.reading_at,
                    start_value=previous["value"],
                    end_value=effective_value,
                    usage=effective_value - previous["value"],
                    unit=reading.unit,
                    duration_seconds=int((reading.reading_at - previous["reading_at"]).total_seconds()),
                ))
        previous_by_type[reading.meter_type] = {
            "id": reading.id,
            "reading_at": reading.reading_at,
            "value": effective_value,
            "unit": reading.unit,
        }
    return intervals[offset:offset + limit]
