from uuid import UUID

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import (
    get_authorized_project_ids,
    require_company_permission,
    require_project_permission,
)
from app.database import get_db
from app.models import (
    Site, Department, Project, Position, ProjectStatusHistory, ProjectPriorityHistory,
    ProjectLocation, ProjectSiteAssignment, ProjectDepartmentAssignment,
)
from app.schemas.organisation import (
    OrganisationCreate,
    OrganisationUpdate,
    OrganisationRead,
    OrganisationShortNameCreate,
    OrganisationShortNameUpdate,
    ProjectCreate,
    ProjectUpdate,
    ProjectRead,
    PositionCreate,
    PositionUpdate,
    PositionRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.sync_events import (
    record_organisation_reference_sync_event,
    record_project_sync_event,
)
from app.request_context import get_client_ip


router = APIRouter(tags=["Organisation"])


def _get_item(db, model, company_id, item_id, *, lock=False):
    statement = select(model).where(
        model.id == item_id,
        model.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    item = db.scalar(statement)
    if item is None:
        raise HTTPException(status_code=404, detail="Record not found.")
    return item


def _audit(db, auth, request, company_id, action, resource, item, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type=resource,
        entity_id=item.id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


def _create(db, auth, request, company_id, resource, model, payload):
    require_company_permission(db, auth, company_id, f"{resource}.manage")
    item = model(company_id=company_id, **payload.model_dump())
    db.add(item)

    try:
        db.flush()
        if isinstance(item, Project):
            record_project_sync_event(
                db,
                project=item,
                actor_user_id=auth.user.id,
                operation_type="create",
            )
            db.add(
                ProjectStatusHistory(
                    company_id=company_id,
                    project_id=item.id,
                    previous_status=None,
                    new_status=item.status,
                    effective_at=datetime.now(timezone.utc),
                    changed_by_user_id=auth.user.id,
                    reason="Initial project status recorded at creation.",
                )
            )
            db.add(
                ProjectPriorityHistory(
                    company_id=company_id,
                    project_id=item.id,
                    previous_priority=None,
                    new_priority=item.priority,
                    effective_at=datetime.now(timezone.utc),
                    changed_by_user_id=auth.user.id,
                    reason="Initial project priority recorded at creation.",
                )
            )
        elif isinstance(item, (Site, Department, Position)):
            record_organisation_reference_sync_event(
                db,
                record=item,
                entity_type=(
                    "site" if isinstance(item, Site)
                    else "department" if isinstance(item, Department)
                    else "position"
                ),
                actor_user_id=auth.user.id,
                operation_type="create",
            )
        _audit(
            db, auth, request, company_id,
            f"{resource}.created", resource, item,
            {"code": item.code, "name": item.name},
        )
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A record with this code already exists in the company.",
        )
    except Exception:
        db.rollback()
        raise


def _update(
    db, auth, request, company_id, item_id,
    resource, model, payload,
):
    if model is Project:
        require_project_permission(
            db, auth, company_id, item_id, f"{resource}.manage"
        )
    else:
        require_company_permission(db, auth, company_id, f"{resource}.manage")
    item = _get_item(db, model, company_id, item_id, lock=True)
    changes = payload.model_dump(exclude_unset=True)

    # Null cannot be used to clear required fields.
    for field in ("code", "name", "is_active", "rain_day_eligible"):
        if field in changes and changes[field] is None:
            changes.pop(field)

    if model is Site and changes.get("is_active") is False and item.is_active:
        active_project_link = db.scalar(
            select(ProjectSiteAssignment.id).where(
                ProjectSiteAssignment.company_id == company_id,
                ProjectSiteAssignment.site_id == item.id,
                or_(
                    ProjectSiteAssignment.end_date.is_(None),
                    ProjectSiteAssignment.end_date >= date.today(),
                ),
            ).limit(1)
        )
        active_location = db.scalar(
            select(ProjectLocation.id).where(
                ProjectLocation.company_id == company_id,
                ProjectLocation.site_id == item.id,
                ProjectLocation.is_active.is_(True),
            ).limit(1)
        )
        if active_project_link is not None or active_location is not None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "A camp/site linked to current or future projects or active project "
                    "locations cannot be deactivated."
                ),
            )

    if (
        model is Department
        and changes.get("is_active") is False
        and item.is_active
    ):
        active_project_link = db.scalar(
            select(ProjectDepartmentAssignment.id).where(
                ProjectDepartmentAssignment.company_id == company_id,
                ProjectDepartmentAssignment.department_id == item.id,
                or_(
                    ProjectDepartmentAssignment.end_date.is_(None),
                    ProjectDepartmentAssignment.end_date >= date.today(),
                ),
            ).limit(1)
        )
        if active_project_link is not None:
            raise HTTPException(
                status_code=409,
                detail="A department linked to a current or future project cannot be deactivated.",
            )

    if isinstance(item, Project):
        if (
            changes.get("is_active") is False
            and item.status not in {"completed", "abandoned"}
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "A project must be Completed or Abandoned before it can be deactivated. "
                    "Use the project lifecycle endpoint to record the formal status first."
                ),
            )
        new_start = changes.get("start_date", item.start_date)
        new_end = changes.get("end_date", item.end_date)
        if new_start is not None and new_end is not None and new_end < new_start:
            raise HTTPException(
                status_code=422,
                detail="Project end date cannot be before its start date.",
            )

    changed = {
        key: value
        for key, value in changes.items()
        if getattr(item, key) != value
    }
    if not changed:
        return item

    for key, value in changed.items():
        setattr(item, key, value)

    try:
        db.flush()
        if isinstance(item, Project):
            record_project_sync_event(
                db,
                project=item,
                actor_user_id=auth.user.id,
                operation_type="update",
                changed_fields=changed.keys(),
            )
        elif isinstance(item, (Site, Department, Position)):
            record_organisation_reference_sync_event(
                db,
                record=item,
                entity_type=(
                    "site" if isinstance(item, Site)
                    else "department" if isinstance(item, Department)
                    else "position"
                ),
                actor_user_id=auth.user.id,
                operation_type="update",
                changed_fields=changed.keys(),
            )
        _audit(
            db, auth, request, company_id,
            f"{resource}.updated", resource, item,
            {"changed_fields": sorted(changed)},
        )
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A record with this code already exists in the company.",
        )
    except Exception:
        db.rollback()
        raise


def _register(resource, model, read_schema, create_schema, update_schema):
    path = f"/companies/{{company_id}}/{resource}"

    def list_items(
        company_id: UUID,
        include_inactive: bool = False,
        limit: int = Query(default=100, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        db: Session = Depends(get_db),
        auth: CurrentAuth = Depends(get_current_auth),
    ):
        if model is Project:
            allowed_project_ids = get_authorized_project_ids(
                db, auth, company_id, f"{resource}.read"
            )
        else:
            require_company_permission(db, auth, company_id, f"{resource}.read")
            allowed_project_ids = None

        statement = select(model).where(model.company_id == company_id)
        if model is Project and allowed_project_ids is not None:
            statement = statement.where(model.id.in_(allowed_project_ids))
        if not include_inactive:
            statement = statement.where(model.is_active.is_(True))
        return db.scalars(
            statement.order_by(model.code, model.id)
            .offset(offset)
            .limit(limit)
        ).all()

    def create_item(
        company_id: UUID,
        payload: create_schema,
        request: Request,
        db: Session = Depends(get_db),
        auth: CurrentAuth = Depends(get_current_auth),
    ):
        return _create(
            db, auth, request, company_id, resource, model, payload
        )

    def get_item(
        company_id: UUID,
        item_id: UUID,
        db: Session = Depends(get_db),
        auth: CurrentAuth = Depends(get_current_auth),
    ):
        if model is Project:
            require_project_permission(
                db, auth, company_id, item_id, f"{resource}.read"
            )
        else:
            require_company_permission(db, auth, company_id, f"{resource}.read")
        item = _get_item(db, model, company_id, item_id)
        if not item.is_active:
            raise HTTPException(status_code=404, detail="Record not found.")
        return item

    def update_item(
        company_id: UUID,
        item_id: UUID,
        payload: update_schema,
        request: Request,
        db: Session = Depends(get_db),
        auth: CurrentAuth = Depends(get_current_auth),
    ):
        return _update(
            db, auth, request, company_id, item_id,
            resource, model, payload,
        )

    router.add_api_route(
        path, list_items, methods=["GET"],
        response_model=list[read_schema],
    )
    router.add_api_route(
        path, create_item, methods=["POST"],
        response_model=read_schema,
        status_code=status.HTTP_201_CREATED,
    )
    router.add_api_route(
        path + "/{item_id}", get_item, methods=["GET"],
        response_model=read_schema,
    )
    router.add_api_route(
        path + "/{item_id}", update_item, methods=["PATCH"],
        response_model=read_schema,
    )


_register(
    "sites", Site, OrganisationRead, OrganisationCreate, OrganisationUpdate
)
_register(
    "departments", Department, OrganisationRead,
    OrganisationShortNameCreate, OrganisationShortNameUpdate,
)
_register(
    "projects", Project, ProjectRead, ProjectCreate, ProjectUpdate
)
_register(
    "positions", Position, PositionRead,
    PositionCreate, PositionUpdate,
)
