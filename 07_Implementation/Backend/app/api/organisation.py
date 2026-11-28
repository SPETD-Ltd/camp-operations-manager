from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import Site, Department, Project, Position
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
from app.request_context import get_client_ip


router = APIRouter(tags=["Organisation"])


def _get_item(db, model, company_id, item_id):
    item = db.scalar(
        select(model).where(
            model.id == item_id,
            model.company_id == company_id,
        )
    )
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
    require_company_permission(db, auth, company_id, f"{resource}.manage")
    item = _get_item(db, model, company_id, item_id)
    changes = payload.model_dump(exclude_unset=True)

    # Null cannot be used to clear required fields.
    for field in ("code", "name", "is_active", "rain_day_eligible"):
        if field in changes and changes[field] is None:
            changes.pop(field)

    if isinstance(item, Project):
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
        require_company_permission(db, auth, company_id, f"{resource}.read")
        statement = select(model).where(model.company_id == company_id)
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
