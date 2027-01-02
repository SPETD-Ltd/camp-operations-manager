from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import (
    require_company_permission,
    require_project_permission,
)
from app.database import get_db
from app.models import (
    Project,
    ProjectLocation,
    ProjectLocationAssignment,
    Site,
)
from app.schemas.project_locations import (
    ProjectLocationAssignmentCreate,
    ProjectLocationAssignmentEnd,
    ProjectLocationAssignmentRead,
    ProjectLocationCreate,
    ProjectLocationRead,
    ProjectLocationUpdate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


company_router = APIRouter(tags=["Project Locations"])
project_router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/locations",
    tags=["Project Locations"],
)


def _audit(
    db: Session,
    auth: CurrentAuth,
    request: Request,
    company_id: UUID,
    entity_type: str,
    entity_id: UUID,
    action: str,
    details: dict,
):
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


def _get_location(
    db: Session, company_id: UUID, location_id: UUID, *, lock=False
):
    statement = select(ProjectLocation).where(
        ProjectLocation.id == location_id,
        ProjectLocation.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    location = db.scalar(statement)
    if location is None:
        raise HTTPException(status_code=404, detail="Project location not found.")
    return location


def _get_project(
    db: Session, company_id: UUID, project_id: UUID, *, lock=False
):
    statement = select(Project).where(
        Project.id == project_id,
        Project.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    project = db.scalar(statement)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


def _validate_site(db: Session, company_id: UUID, site_id: UUID | None):
    if site_id is None:
        return
    site = db.scalar(
        select(Site).where(
            Site.id == site_id,
            Site.company_id == company_id,
            Site.is_active.is_(True),
        ).with_for_update()
    )
    if site is None:
        raise HTTPException(
            status_code=422,
            detail="The selected camp/site does not exist, is inactive, or belongs to another company.",
        )


def _overlaps(existing, start_date: date, end_date: date | None) -> bool:
    proposed_end = end_date or date.max
    existing_end = existing.end_date or date.max
    return existing.start_date <= proposed_end and existing_end >= start_date


def _audit_value(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (UUID, Decimal)):
        return str(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


@company_router.get(
    "/companies/{company_id}/project-locations",
    response_model=list[ProjectLocationRead],
)
def list_project_locations(
    company_id: UUID,
    include_inactive: bool = False,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(
        db, auth, company_id, "project_locations.read"
    )
    statement = select(ProjectLocation).where(
        ProjectLocation.company_id == company_id
    )
    if not include_inactive:
        statement = statement.where(ProjectLocation.is_active.is_(True))
    return db.scalars(
        statement.order_by(ProjectLocation.code, ProjectLocation.id)
        .offset(offset)
        .limit(limit)
    ).all()


@company_router.post(
    "/companies/{company_id}/project-locations",
    response_model=ProjectLocationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_project_location(
    company_id: UUID,
    payload: ProjectLocationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(
        db, auth, company_id, "project_locations.manage"
    )
    _validate_site(db, company_id, payload.site_id)
    location = ProjectLocation(
        company_id=company_id,
        recorded_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(location)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "project_location", location.id, "project_location.created",
            {"code": location.code, "name": location.name},
        )
        db.commit()
        db.refresh(location)
        return location
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A project location with this code already exists in the company.",
        )
    except Exception:
        db.rollback()
        raise


@company_router.patch(
    "/companies/{company_id}/project-locations/{location_id}",
    response_model=ProjectLocationRead,
)
def update_project_location(
    company_id: UUID,
    location_id: UUID,
    payload: ProjectLocationUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(
        db, auth, company_id, "project_locations.manage"
    )
    location = _get_location(db, company_id, location_id, lock=True)
    changes = payload.model_dump(exclude_unset=True)
    for field in ("code", "name", "is_active"):
        if field in changes and changes[field] is None:
            changes.pop(field)

    new_latitude = changes.get("latitude", location.latitude)
    new_longitude = changes.get("longitude", location.longitude)
    if (new_latitude is None) != (new_longitude is None):
        raise HTTPException(
            status_code=422,
            detail="Latitude and longitude must be provided together.",
        )

    if "site_id" in changes and changes["site_id"] != location.site_id:
        existing_assignment_id = db.scalar(
            select(ProjectLocationAssignment.id)
            .where(
                ProjectLocationAssignment.company_id == company_id,
                ProjectLocationAssignment.location_id == location_id,
            )
            .limit(1)
        )
        if existing_assignment_id is not None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "A project location's site association cannot be changed after "
                    "it has been assigned to a project. Create a new location to "
                    "preserve the existing assignment history."
                ),
            )
    if "site_id" in changes:
        _validate_site(db, company_id, changes["site_id"])

    if changes.get("is_active") is False and location.is_active:
        active_assignment = db.scalar(
            select(ProjectLocationAssignment.id).where(
                ProjectLocationAssignment.company_id == company_id,
                ProjectLocationAssignment.location_id == location_id,
                or_(
                    ProjectLocationAssignment.end_date.is_(None),
                    ProjectLocationAssignment.end_date >= date.today(),
                ),
            ).limit(1)
        )
        if active_assignment is not None:
            raise HTTPException(
                status_code=409,
                detail="A location linked to a current or future project cannot be deactivated.",
            )

    coordinate_change = (
        new_latitude != location.latitude
        or new_longitude != location.longitude
    )
    changes_for_audit = {}
    for key, value in changes.items():
        previous_value = getattr(location, key)
        if previous_value != value:
            changes_for_audit[key] = {
                "from": _audit_value(previous_value),
                "to": _audit_value(value),
            }
            setattr(location, key, value)

    if coordinate_change:
        changes_for_audit["verified_by_user_id"] = {
            "from": _audit_value(location.verified_by_user_id),
            "to": None,
        }
        changes_for_audit["verified_at"] = {
            "from": _audit_value(location.verified_at),
            "to": None,
        }
        location.verified_by_user_id = None
        location.verified_at = None

    if not changes_for_audit:
        return location

    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "project_location", location.id, "project_location.updated",
            {"changes": changes_for_audit},
        )
        db.commit()
        db.refresh(location)
        return location
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The location update conflicts with an existing company record.",
        )
    except Exception:
        db.rollback()
        raise


@company_router.post(
    "/companies/{company_id}/project-locations/{location_id}/verify",
    response_model=ProjectLocationRead,
)
def verify_project_location(
    company_id: UUID,
    location_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(
        db, auth, company_id, "project_locations.manage"
    )
    location = _get_location(db, company_id, location_id, lock=True)
    if not location.is_active:
        raise HTTPException(status_code=409, detail="An inactive location cannot be verified.")
    if location.latitude is None or location.longitude is None:
        raise HTTPException(
            status_code=409,
            detail="Coordinates must be recorded before the location can be verified.",
        )

    location.verified_by_user_id = auth.user.id
    location.verified_at = datetime.now(timezone.utc)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "project_location", location.id, "project_location.verified",
            {
                "latitude": str(location.latitude),
                "longitude": str(location.longitude),
                "verified_at": location.verified_at.isoformat(),
            },
        )
        db.commit()
        db.refresh(location)
        return location
    except Exception:
        db.rollback()
        raise


@project_router.get(
    "",
    response_model=list[ProjectLocationAssignmentRead],
)
def list_project_location_assignments(
    company_id: UUID,
    project_id: UUID,
    as_of: date | None = None,
    include_history: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "project_locations.read"
    )
    _get_project(db, company_id, project_id)
    statement = (
        select(ProjectLocationAssignment, ProjectLocation)
        .join(
            ProjectLocation,
            (ProjectLocation.id == ProjectLocationAssignment.location_id)
            & (ProjectLocation.company_id == ProjectLocationAssignment.company_id),
        )
        .where(
            ProjectLocationAssignment.company_id == company_id,
            ProjectLocationAssignment.project_id == project_id,
        )
    )
    if not include_history:
        target_date = as_of or date.today()
        statement = statement.where(
            ProjectLocationAssignment.start_date <= target_date,
            or_(
                ProjectLocationAssignment.end_date.is_(None),
                ProjectLocationAssignment.end_date >= target_date,
            ),
        )
    rows = db.execute(
        statement.order_by(
            ProjectLocationAssignment.relationship_type,
            ProjectLocationAssignment.start_date.desc(),
            ProjectLocationAssignment.id,
        )
    ).all()
    return [
        {
            "id": assignment.id,
            "company_id": assignment.company_id,
            "project_id": assignment.project_id,
            "location_id": assignment.location_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "location": location,
        }
        for assignment, location in rows
    ]


@project_router.post(
    "",
    response_model=ProjectLocationAssignmentRead,
    status_code=status.HTTP_201_CREATED,
)
def assign_project_location(
    company_id: UUID,
    project_id: UUID,
    payload: ProjectLocationAssignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "project_locations.manage"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active:
        raise HTTPException(status_code=409, detail="An inactive project cannot receive a location.")

    location = _get_location(db, company_id, payload.location_id, lock=True)
    if not location.is_active:
        raise HTTPException(status_code=409, detail="An inactive location cannot be assigned.")

    existing = db.scalars(
        select(ProjectLocationAssignment).where(
            ProjectLocationAssignment.company_id == company_id,
            ProjectLocationAssignment.project_id == project_id,
            ProjectLocationAssignment.location_id == payload.location_id,
            ProjectLocationAssignment.relationship_type == payload.relationship_type,
        ).with_for_update()
    ).all()
    if any(_overlaps(item, payload.start_date, None) for item in existing):
        raise HTTPException(
            status_code=409,
            detail="This project already has an overlapping assignment for that location and relationship.",
        )

    assignment = ProjectLocationAssignment(
        company_id=company_id,
        project_id=project_id,
        location_id=location.id,
        relationship_type=payload.relationship_type,
        start_date=payload.start_date,
        assigned_by_user_id=auth.user.id,
        notes=payload.notes,
    )
    db.add(assignment)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "project_location_assignment", assignment.id,
            "project_location_assignment.created",
            {
                "project_id": str(project_id),
                "location_id": str(location.id),
                "relationship_type": assignment.relationship_type,
                "start_date": assignment.start_date.isoformat(),
            },
        )
        db.commit()
        db.refresh(assignment)
        return {
            "id": assignment.id,
            "company_id": assignment.company_id,
            "project_id": assignment.project_id,
            "location_id": assignment.location_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "location": location,
        }
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The project-location assignment conflicts with an existing record.",
        )
    except Exception:
        db.rollback()
        raise


@project_router.post(
    "/{assignment_id}/end",
    response_model=ProjectLocationAssignmentRead,
)
def end_project_location_assignment(
    company_id: UUID,
    project_id: UUID,
    assignment_id: UUID,
    payload: ProjectLocationAssignmentEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "project_locations.manage"
    )
    _get_project(db, company_id, project_id, lock=True)
    assignment = db.scalar(
        select(ProjectLocationAssignment)
        .where(
            ProjectLocationAssignment.id == assignment_id,
            ProjectLocationAssignment.company_id == company_id,
            ProjectLocationAssignment.project_id == project_id,
        )
        .with_for_update()
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Project-location assignment not found.")
    if assignment.end_date is not None:
        raise HTTPException(status_code=409, detail="This project-location assignment has already ended.")
    if payload.end_date < assignment.start_date:
        raise HTTPException(status_code=422, detail="End date cannot be before the assignment start date.")

    assignment.end_date = payload.end_date
    location = _get_location(db, company_id, assignment.location_id)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "project_location_assignment", assignment.id,
            "project_location_assignment.ended",
            {"end_date": payload.end_date.isoformat()},
        )
        db.commit()
        db.refresh(assignment)
        return {
            "id": assignment.id,
            "company_id": assignment.company_id,
            "project_id": assignment.project_id,
            "location_id": assignment.location_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "location": location,
        }
    except Exception:
        db.rollback()
        raise
