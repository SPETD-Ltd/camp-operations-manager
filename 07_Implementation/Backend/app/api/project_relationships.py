from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import (
    Department,
    Project,
    ProjectDepartmentAssignment,
    ProjectSiteAssignment,
    Site,
)
from app.schemas.project_relationships import (
    ProjectDepartmentAssignmentCreate,
    ProjectDepartmentAssignmentRead,
    ProjectRelationshipEnd,
    ProjectSiteAssignmentCreate,
    ProjectSiteAssignmentRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.sync_events import record_project_relationship_sync_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}",
    tags=["Project Relationships"],
)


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


def _overlaps(existing, start_date: date, end_date: date | None = None) -> bool:
    proposed_end = end_date or date.max
    existing_end = existing.end_date or date.max
    return existing.start_date <= proposed_end and existing_end >= start_date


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


@router.get("/sites", response_model=list[ProjectSiteAssignmentRead])
def list_project_sites(
    company_id: UUID,
    project_id: UUID,
    as_of: date | None = None,
    include_history: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.read"
    )
    _get_project(db, company_id, project_id)
    statement = (
        select(ProjectSiteAssignment, Site)
        .join(
            Site,
            (Site.id == ProjectSiteAssignment.site_id)
            & (Site.company_id == ProjectSiteAssignment.company_id),
        )
        .where(
            ProjectSiteAssignment.company_id == company_id,
            ProjectSiteAssignment.project_id == project_id,
        )
    )
    if not include_history:
        target_date = as_of or date.today()
        statement = statement.where(
            ProjectSiteAssignment.start_date <= target_date,
            or_(
                ProjectSiteAssignment.end_date.is_(None),
                ProjectSiteAssignment.end_date >= target_date,
            ),
        )
    rows = db.execute(
        statement.order_by(
            ProjectSiteAssignment.relationship_type,
            ProjectSiteAssignment.start_date.desc(),
            ProjectSiteAssignment.id,
        )
    ).all()
    return [
        {
            "id": assignment.id,
            "company_id": assignment.company_id,
            "project_id": assignment.project_id,
            "site_id": assignment.site_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "site": site,
        }
        for assignment, site in rows
    ]


@router.post("/sites", response_model=ProjectSiteAssignmentRead, status_code=201)
def assign_project_site(
    company_id: UUID,
    project_id: UUID,
    payload: ProjectSiteAssignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.manage"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active:
        raise HTTPException(status_code=409, detail="An inactive project cannot receive a camp assignment.")

    site = db.scalar(
        select(Site).where(
            Site.id == payload.site_id,
            Site.company_id == company_id,
            Site.is_active.is_(True),
        ).with_for_update()
    )
    if site is None:
        raise HTTPException(
            status_code=422,
            detail="The selected camp/site does not exist, is inactive, or belongs to another company.",
        )

    existing = db.scalars(
        select(ProjectSiteAssignment).where(
            ProjectSiteAssignment.company_id == company_id,
            ProjectSiteAssignment.project_id == project_id,
        ).with_for_update()
    ).all()
    if any(
        item.site_id == payload.site_id
        and _overlaps(item, payload.start_date)
        for item in existing
    ):
        raise HTTPException(
            status_code=409,
            detail="This camp/site already has an overlapping relationship with the project.",
        )
    assignment = ProjectSiteAssignment(
        company_id=company_id,
        project_id=project_id,
        site_id=site.id,
        relationship_type=payload.relationship_type,
        start_date=payload.start_date,
        assigned_by_user_id=auth.user.id,
        notes=payload.notes,
    )
    db.add(assignment)
    try:
        db.flush()
        record_project_relationship_sync_event(
            db,
            record=assignment,
            entity_type="project_site_assignment",
            actor_user_id=auth.user.id,
            operation_type="create",
        )
        _audit(
            db, auth, request, company_id,
            "project_site_assignment", assignment.id,
            "project_site_assignment.created",
            {
                "project_id": str(project_id),
                "site_id": str(site.id),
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
            "site_id": assignment.site_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "site": site,
        }
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The project/camp relationship conflicts with an existing record.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/sites/{assignment_id}/end",
    response_model=ProjectSiteAssignmentRead,
)
def end_project_site_assignment(
    company_id: UUID,
    project_id: UUID,
    assignment_id: UUID,
    payload: ProjectRelationshipEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.manage"
    )
    _get_project(db, company_id, project_id, lock=True)
    assignment = db.scalar(
        select(ProjectSiteAssignment)
        .where(
            ProjectSiteAssignment.id == assignment_id,
            ProjectSiteAssignment.company_id == company_id,
            ProjectSiteAssignment.project_id == project_id,
        )
        .with_for_update()
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Project camp assignment not found.")
    if assignment.end_date is not None:
        raise HTTPException(status_code=409, detail="This project camp assignment has already ended.")
    if payload.end_date < assignment.start_date:
        raise HTTPException(status_code=422, detail="End date cannot be before the assignment start date.")
    assignment.end_date = payload.end_date
    site = db.get(Site, assignment.site_id)
    try:
        db.flush()
        record_project_relationship_sync_event(
            db,
            record=assignment,
            entity_type="project_site_assignment",
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"end_date"},
        )
        _audit(
            db, auth, request, company_id,
            "project_site_assignment", assignment.id,
            "project_site_assignment.ended",
            {"end_date": payload.end_date.isoformat()},
        )
        db.commit()
        db.refresh(assignment)
        return {
            "id": assignment.id,
            "company_id": assignment.company_id,
            "project_id": assignment.project_id,
            "site_id": assignment.site_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "site": site,
        }
    except Exception:
        db.rollback()
        raise


@router.get(
    "/departments",
    response_model=list[ProjectDepartmentAssignmentRead],
)
def list_project_departments(
    company_id: UUID,
    project_id: UUID,
    as_of: date | None = None,
    include_history: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.read"
    )
    _get_project(db, company_id, project_id)
    statement = (
        select(ProjectDepartmentAssignment, Department)
        .join(
            Department,
            (Department.id == ProjectDepartmentAssignment.department_id)
            & (Department.company_id == ProjectDepartmentAssignment.company_id),
        )
        .where(
            ProjectDepartmentAssignment.company_id == company_id,
            ProjectDepartmentAssignment.project_id == project_id,
        )
    )
    if not include_history:
        target_date = as_of or date.today()
        statement = statement.where(
            ProjectDepartmentAssignment.start_date <= target_date,
            or_(
                ProjectDepartmentAssignment.end_date.is_(None),
                ProjectDepartmentAssignment.end_date >= target_date,
            ),
        )
    rows = db.execute(
        statement.order_by(
            ProjectDepartmentAssignment.relationship_type,
            ProjectDepartmentAssignment.start_date.desc(),
            ProjectDepartmentAssignment.id,
        )
    ).all()
    return [
        {
            "id": assignment.id,
            "company_id": assignment.company_id,
            "project_id": assignment.project_id,
            "department_id": assignment.department_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "department": department,
        }
        for assignment, department in rows
    ]


@router.post(
    "/departments",
    response_model=ProjectDepartmentAssignmentRead,
    status_code=201,
)
def assign_project_department(
    company_id: UUID,
    project_id: UUID,
    payload: ProjectDepartmentAssignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.manage"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active:
        raise HTTPException(status_code=409, detail="An inactive project cannot receive a department assignment.")

    department = db.scalar(
        select(Department).where(
            Department.id == payload.department_id,
            Department.company_id == company_id,
            Department.is_active.is_(True),
        ).with_for_update()
    )
    if department is None:
        raise HTTPException(
            status_code=422,
            detail="The selected department does not exist, is inactive, or belongs to another company.",
        )

    existing = db.scalars(
        select(ProjectDepartmentAssignment).where(
            ProjectDepartmentAssignment.company_id == company_id,
            ProjectDepartmentAssignment.project_id == project_id,
        ).with_for_update()
    ).all()
    if any(
        item.department_id == payload.department_id
        and _overlaps(item, payload.start_date)
        for item in existing
    ):
        raise HTTPException(
            status_code=409,
            detail="This department already has an overlapping relationship with the project.",
        )
    assignment = ProjectDepartmentAssignment(
        company_id=company_id,
        project_id=project_id,
        department_id=department.id,
        relationship_type=payload.relationship_type,
        start_date=payload.start_date,
        assigned_by_user_id=auth.user.id,
        notes=payload.notes,
    )
    db.add(assignment)
    try:
        db.flush()
        record_project_relationship_sync_event(
            db,
            record=assignment,
            entity_type="project_department_assignment",
            actor_user_id=auth.user.id,
            operation_type="create",
        )
        _audit(
            db, auth, request, company_id,
            "project_department_assignment", assignment.id,
            "project_department_assignment.created",
            {
                "project_id": str(project_id),
                "department_id": str(department.id),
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
            "department_id": assignment.department_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "department": department,
        }
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The project/department relationship conflicts with an existing record.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/departments/{assignment_id}/end",
    response_model=ProjectDepartmentAssignmentRead,
)
def end_project_department_assignment(
    company_id: UUID,
    project_id: UUID,
    assignment_id: UUID,
    payload: ProjectRelationshipEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.manage"
    )
    _get_project(db, company_id, project_id, lock=True)
    assignment = db.scalar(
        select(ProjectDepartmentAssignment)
        .where(
            ProjectDepartmentAssignment.id == assignment_id,
            ProjectDepartmentAssignment.company_id == company_id,
            ProjectDepartmentAssignment.project_id == project_id,
        )
        .with_for_update()
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Project department assignment not found.")
    if assignment.end_date is not None:
        raise HTTPException(status_code=409, detail="This project department assignment has already ended.")
    if payload.end_date < assignment.start_date:
        raise HTTPException(status_code=422, detail="End date cannot be before the assignment start date.")
    assignment.end_date = payload.end_date
    department = db.get(Department, assignment.department_id)
    try:
        db.flush()
        record_project_relationship_sync_event(
            db,
            record=assignment,
            entity_type="project_department_assignment",
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"end_date"},
        )
        _audit(
            db, auth, request, company_id,
            "project_department_assignment", assignment.id,
            "project_department_assignment.ended",
            {"end_date": payload.end_date.isoformat()},
        )
        db.commit()
        db.refresh(assignment)
        return {
            "id": assignment.id,
            "company_id": assignment.company_id,
            "project_id": assignment.project_id,
            "department_id": assignment.department_id,
            "relationship_type": assignment.relationship_type,
            "start_date": assignment.start_date,
            "end_date": assignment.end_date,
            "assigned_by_user_id": assignment.assigned_by_user_id,
            "notes": assignment.notes,
            "department": department,
        }
    except Exception:
        db.rollback()
        raise
