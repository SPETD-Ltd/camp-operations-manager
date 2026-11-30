from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import AuthorisationDefinition, CompetencyDefinition
from app.schemas.competency import (
    AuthorisationDefinitionCreate,
    AuthorisationDefinitionRead,
    CompetencyDefinitionCreate,
    CompetencyDefinitionRead,
    DefinitionActiveUpdate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


competency_router = APIRouter(
    prefix="/companies/{company_id}/competency-definitions",
    tags=["Competency Definitions"],
)
authorisation_router = APIRouter(
    prefix="/companies/{company_id}/authorisation-definitions",
    tags=["Authorisation Definitions"],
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


@competency_router.get("", response_model=list[CompetencyDefinitionRead])
def list_competency_definitions(
    company_id: UUID,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "competencies.read")
    statement = select(CompetencyDefinition).where(
        CompetencyDefinition.company_id == company_id
    )
    if not include_inactive:
        statement = statement.where(CompetencyDefinition.is_active.is_(True))
    return db.scalars(
        statement.order_by(CompetencyDefinition.category_code, CompetencyDefinition.name)
    ).all()


@competency_router.post("", response_model=CompetencyDefinitionRead, status_code=201)
def create_competency_definition(
    company_id: UUID,
    payload: CompetencyDefinitionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "competencies.manage")
    definition = CompetencyDefinition(company_id=company_id, **payload.model_dump())
    db.add(definition)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "competency_definition", definition.id,
            "competency_definition.created",
            {"code": definition.code, "name": definition.name, "category_code": definition.category_code},
        )
        db.commit()
        db.refresh(definition)
        return definition
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A competency definition with this code already exists.")
    except Exception:
        db.rollback()
        raise


@competency_router.patch("/{definition_id}/active", response_model=CompetencyDefinitionRead)
def set_competency_definition_active(
    company_id: UUID,
    definition_id: UUID,
    payload: DefinitionActiveUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "competencies.manage")
    definition = db.scalar(
        select(CompetencyDefinition).where(
            CompetencyDefinition.id == definition_id,
            CompetencyDefinition.company_id == company_id,
        ).with_for_update()
    )
    if definition is None:
        raise HTTPException(status_code=404, detail="Competency definition not found.")
    if definition.is_active == payload.is_active:
        return definition
    definition.is_active = payload.is_active
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "competency_definition", definition.id,
            "competency_definition.active_changed",
            {"is_active": payload.is_active},
        )
        db.commit()
        db.refresh(definition)
        return definition
    except Exception:
        db.rollback()
        raise


@authorisation_router.get("", response_model=list[AuthorisationDefinitionRead])
def list_authorisation_definitions(
    company_id: UUID,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "authorisations.read")
    statement = select(AuthorisationDefinition).where(
        AuthorisationDefinition.company_id == company_id
    )
    if not include_inactive:
        statement = statement.where(AuthorisationDefinition.is_active.is_(True))
    return db.scalars(
        statement.order_by(AuthorisationDefinition.scope_type, AuthorisationDefinition.name)
    ).all()


@authorisation_router.post("", response_model=AuthorisationDefinitionRead, status_code=201)
def create_authorisation_definition(
    company_id: UUID,
    payload: AuthorisationDefinitionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "authorisations.manage")
    definition = AuthorisationDefinition(company_id=company_id, **payload.model_dump())
    db.add(definition)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "authorisation_definition", definition.id,
            "authorisation_definition.created",
            {"code": definition.code, "name": definition.name, "scope_type": definition.scope_type},
        )
        db.commit()
        db.refresh(definition)
        return definition
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An authorisation definition with this code already exists.")
    except Exception:
        db.rollback()
        raise


@authorisation_router.patch("/{definition_id}/active", response_model=AuthorisationDefinitionRead)
def set_authorisation_definition_active(
    company_id: UUID,
    definition_id: UUID,
    payload: DefinitionActiveUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "authorisations.manage")
    definition = db.scalar(
        select(AuthorisationDefinition).where(
            AuthorisationDefinition.id == definition_id,
            AuthorisationDefinition.company_id == company_id,
        ).with_for_update()
    )
    if definition is None:
        raise HTTPException(status_code=404, detail="Authorisation definition not found.")
    if definition.is_active == payload.is_active:
        return definition
    definition.is_active = payload.is_active
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "authorisation_definition", definition.id,
            "authorisation_definition.active_changed",
            {"is_active": payload.is_active},
        )
        db.commit()
        db.refresh(definition)
        return definition
    except Exception:
        db.rollback()
        raise
