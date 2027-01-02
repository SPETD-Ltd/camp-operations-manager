from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import (
    Employee,
    OperationalActivity,
    OperationalMilestone,
    OperationalPlan,
    OperationalPlanRevision,
    OperationalWorkStage,
    Project,
    ProjectLocation,
    ProjectLocationAssignment,
)
from app.schemas.operational_work import (
    ActivityCreate,
    ActivityRead,
    ActivityUpdate,
    MilestoneCreate,
    MilestoneRead,
    MilestoneUpdate,
    WorkStageCreate,
    WorkStageRead,
    WorkStageUpdate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_interval
from app.request_context import get_client_ip


router = APIRouter(
    prefix=(
        "/companies/{company_id}/projects/{project_id}/operational-plans/"
        "{plan_id}/revisions/{revision_id}"
    ),
    tags=["Operational Plan Structure"],
)


def _context(
    db: Session,
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    *,
    write=False,
):
    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.company_id == company_id,
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    plan_statement = select(OperationalPlan).where(
        OperationalPlan.id == plan_id,
        OperationalPlan.company_id == company_id,
        OperationalPlan.project_id == project_id,
    )
    revision_statement = select(OperationalPlanRevision).where(
        OperationalPlanRevision.id == revision_id,
        OperationalPlanRevision.company_id == company_id,
        OperationalPlanRevision.project_id == project_id,
        OperationalPlanRevision.plan_id == plan_id,
    )
    if write:
        plan_statement = plan_statement.with_for_update()
        revision_statement = revision_statement.with_for_update()

    plan = db.scalar(plan_statement)
    if plan is None:
        raise HTTPException(status_code=404, detail="Operational plan not found.")
    revision = db.scalar(revision_statement)
    if revision is None:
        raise HTTPException(status_code=404, detail="Operational plan revision not found.")

    if write:
        if not plan.is_active or not project.is_active or project.status in {"completed", "abandoned"}:
            raise HTTPException(
                status_code=409,
                detail="The plan structure cannot be changed for an inactive or closed project.",
            )
        if revision.status != "draft":
            raise HTTPException(
                status_code=409,
                detail="Only a draft plan revision can have its structure changed.",
            )
    return project, plan, revision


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


def _validate_dates(
    revision: OperationalPlanRevision,
    planned_start: date | None,
    planned_completion: date | None,
    *,
    parent_start: date | None = None,
    parent_completion: date | None = None,
):
    if (
        planned_start is not None
        and planned_completion is not None
        and planned_completion < planned_start
    ):
        raise HTTPException(
            status_code=422,
            detail="Planned completion cannot precede planned start.",
        )
    if revision.planned_start_date is not None:
        if planned_start is not None and planned_start < revision.planned_start_date:
            raise HTTPException(
                status_code=422,
                detail="Work cannot start before the operational plan's planned start.",
            )
        if planned_completion is not None and planned_completion < revision.planned_start_date:
            raise HTTPException(
                status_code=422,
                detail="Work cannot finish before the operational plan's planned start.",
            )
    if revision.planned_completion_date is not None:
        if planned_start is not None and planned_start > revision.planned_completion_date:
            raise HTTPException(
                status_code=422,
                detail="Work cannot start after the operational plan's planned completion.",
            )
        if planned_completion is not None and planned_completion > revision.planned_completion_date:
            raise HTTPException(
                status_code=422,
                detail="Work cannot finish after the operational plan's planned completion.",
            )
    if parent_start is not None:
        if planned_start is not None and planned_start < parent_start:
            raise HTTPException(status_code=422, detail="Work cannot start before its parent stage.")
        if planned_completion is not None and planned_completion < parent_start:
            raise HTTPException(status_code=422, detail="Work cannot finish before its parent stage starts.")
    if parent_completion is not None:
        if planned_start is not None and planned_start > parent_completion:
            raise HTTPException(status_code=422, detail="Work cannot start after its parent stage.")
        if planned_completion is not None and planned_completion > parent_completion:
            raise HTTPException(status_code=422, detail="Work cannot finish after its parent stage.")


def _validate_employee(
    db: Session,
    company_id: UUID,
    employee_id: UUID | None,
    start_date: date,
    end_date: date | None = None,
):
    if employee_id is None:
        return
    employee = db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ).with_for_update()
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Responsible employee not found.")
    if not employee.is_active:
        raise HTTPException(status_code=409, detail="An inactive employee cannot be made responsible for planned work.")
    require_employee_employment_interval(
        db,
        employee,
        start_date,
        end_date,
        detail="The planned work dates must fall within the responsible employee's recorded employment period.",
    )


def _validate_location(
    db: Session,
    company_id: UUID,
    project_id: UUID,
    revision: OperationalPlanRevision,
    location_id: UUID | None,
    planned_start: date | None,
    planned_completion: date | None,
):
    if location_id is None:
        return
    location = db.scalar(
        select(ProjectLocation).where(
            ProjectLocation.id == location_id,
            ProjectLocation.company_id == company_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=404, detail="Project location not found.")
    if not location.is_active:
        raise HTTPException(status_code=409, detail="An inactive project location cannot be used.")

    target_start = planned_start or revision.planned_start_date or date.today()
    target_end = planned_completion or revision.planned_completion_date
    statement = select(ProjectLocationAssignment.id).where(
        ProjectLocationAssignment.company_id == company_id,
        ProjectLocationAssignment.project_id == project_id,
        ProjectLocationAssignment.location_id == location_id,
        ProjectLocationAssignment.start_date <= target_start,
        (
            ProjectLocationAssignment.end_date.is_(None)
            | (ProjectLocationAssignment.end_date >= target_start)
        ),
    )
    if target_end is not None:
        statement = statement.where(
            ProjectLocationAssignment.end_date.is_(None)
            | (ProjectLocationAssignment.end_date >= target_end)
        )
    if db.scalar(statement.limit(1)) is None:
        raise HTTPException(
            status_code=409,
            detail="The location is not assigned to this project for the planned work period.",
        )


def _get_stage(
    db: Session,
    company_id: UUID,
    project_id: UUID,
    revision_id: UUID,
    stage_id: UUID,
    *,
    lock=False,
):
    statement = select(OperationalWorkStage).where(
        OperationalWorkStage.id == stage_id,
        OperationalWorkStage.company_id == company_id,
        OperationalWorkStage.project_id == project_id,
        OperationalWorkStage.plan_revision_id == revision_id,
    )
    if lock:
        statement = statement.with_for_update()
    stage = db.scalar(statement)
    if stage is None:
        raise HTTPException(status_code=404, detail="Work stage not found in this plan revision.")
    return stage


def _get_activity(
    db: Session,
    company_id: UUID,
    project_id: UUID,
    revision_id: UUID,
    activity_id: UUID,
    *,
    lock=False,
):
    statement = select(OperationalActivity).where(
        OperationalActivity.id == activity_id,
        OperationalActivity.company_id == company_id,
        OperationalActivity.project_id == project_id,
        OperationalActivity.plan_revision_id == revision_id,
    )
    if lock:
        statement = statement.with_for_update()
    activity = db.scalar(statement)
    if activity is None:
        raise HTTPException(status_code=404, detail="Activity not found in this plan revision.")
    return activity


def _get_milestone(
    db: Session,
    company_id: UUID,
    project_id: UUID,
    revision_id: UUID,
    milestone_id: UUID,
    *,
    lock=False,
):
    statement = select(OperationalMilestone).where(
        OperationalMilestone.id == milestone_id,
        OperationalMilestone.company_id == company_id,
        OperationalMilestone.project_id == project_id,
        OperationalMilestone.plan_revision_id == revision_id,
    )
    if lock:
        statement = statement.with_for_update()
    milestone = db.scalar(statement)
    if milestone is None:
        raise HTTPException(status_code=404, detail="Milestone not found in this plan revision.")
    return milestone


def _write_permission(db, auth, company_id, project_id):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.propose"
    )


def _read_permission(db, auth, company_id, project_id):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.read"
    )


@router.get("/stages", response_model=list[WorkStageRead])
def list_work_stages(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _read_permission(db, auth, company_id, project_id)
    _context(db, company_id, project_id, plan_id, revision_id)
    return db.scalars(
        select(OperationalWorkStage)
        .where(
            OperationalWorkStage.company_id == company_id,
            OperationalWorkStage.project_id == project_id,
            OperationalWorkStage.plan_revision_id == revision_id,
        )
        .order_by(OperationalWorkStage.sequence_no, OperationalWorkStage.stage_code)
    ).all()


@router.post("/stages", response_model=WorkStageRead, status_code=201)
def create_work_stage(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    payload: WorkStageCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _, _, revision = _context(
        db, company_id, project_id, plan_id, revision_id, write=True
    )
    _validate_dates(revision, payload.planned_start_date, payload.planned_completion_date)
    _validate_employee(
        db, company_id, payload.responsible_employee_id,
        payload.planned_start_date or revision.planned_start_date or date.today(),
        payload.planned_completion_date or revision.planned_completion_date,
    )
    _validate_location(
        db, company_id, project_id, revision, payload.project_location_id,
        payload.planned_start_date, payload.planned_completion_date,
    )
    stage = OperationalWorkStage(
        company_id=company_id,
        project_id=project_id,
        plan_revision_id=revision_id,
        **payload.model_dump(),
    )
    db.add(stage)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "operational_work_stage", stage.id,
            "operational_work_stage.created",
            {"plan_id": str(plan_id), "revision_id": str(revision_id), "stage_code": stage.stage_code},
        )
        db.commit()
        db.refresh(stage)
        return stage
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The stage code already exists in this plan revision.")
    except Exception:
        db.rollback()
        raise


@router.patch("/stages/{stage_id}", response_model=WorkStageRead)
def update_work_stage(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    stage_id: UUID,
    payload: WorkStageUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _, _, revision = _context(
        db, company_id, project_id, plan_id, revision_id, write=True
    )
    stage = _get_stage(db, company_id, project_id, revision_id, stage_id, lock=True)
    changes = payload.model_dump(exclude_unset=True)
    for required_field in ("name", "sequence_no"):
        if required_field in changes and changes[required_field] is None:
            raise HTTPException(status_code=422, detail=f"{required_field} cannot be cleared.")
    merged = {
        "planned_start_date": changes.get("planned_start_date", stage.planned_start_date),
        "planned_completion_date": changes.get("planned_completion_date", stage.planned_completion_date),
    }
    _validate_dates(revision, merged["planned_start_date"], merged["planned_completion_date"])
    _validate_employee(
        db, company_id, changes.get("responsible_employee_id", stage.responsible_employee_id),
        merged["planned_start_date"] or revision.planned_start_date or date.today(),
        merged["planned_completion_date"] or revision.planned_completion_date,
    )
    _validate_location(
        db, company_id, project_id, revision,
        changes.get("project_location_id", stage.project_location_id),
        merged["planned_start_date"], merged["planned_completion_date"],
    )
    child_activities = db.scalars(
        select(OperationalActivity).where(
            OperationalActivity.company_id == company_id,
            OperationalActivity.plan_revision_id == revision_id,
            OperationalActivity.stage_id == stage_id,
        )
    ).all()
    for child in child_activities:
        _validate_dates(
            revision,
            child.planned_start_date,
            child.planned_completion_date,
            parent_start=merged["planned_start_date"],
            parent_completion=merged["planned_completion_date"],
        )
    child_milestones = db.scalars(
        select(OperationalMilestone).where(
            OperationalMilestone.company_id == company_id,
            OperationalMilestone.plan_revision_id == revision_id,
            OperationalMilestone.stage_id == stage_id,
        )
    ).all()
    for child in child_milestones:
        if child.planned_date is not None:
            if merged["planned_start_date"] and child.planned_date < merged["planned_start_date"]:
                raise HTTPException(status_code=409, detail="The revised stage dates would exclude an existing milestone.")
            if merged["planned_completion_date"] and child.planned_date > merged["planned_completion_date"]:
                raise HTTPException(status_code=409, detail="The revised stage dates would exclude an existing milestone.")
    changed = {}
    for field, value in changes.items():
        previous = getattr(stage, field)
        if previous != value:
            changed[field] = {"from": str(previous) if previous is not None else None,
                              "to": str(value) if value is not None else None}
            setattr(stage, field, value)
    if not changed:
        return stage
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "operational_work_stage", stage.id,
            "operational_work_stage.updated", {"changes": changed},
        )
        db.commit()
        db.refresh(stage)
        return stage
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The stage update conflicts with existing plan structure.")
    except Exception:
        db.rollback()
        raise


@router.delete("/stages/{stage_id}", status_code=204)
def delete_work_stage(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    stage_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _context(db, company_id, project_id, plan_id, revision_id, write=True)
    stage = _get_stage(db, company_id, project_id, revision_id, stage_id, lock=True)
    has_activities = db.scalar(
        select(OperationalActivity.id).where(
            OperationalActivity.company_id == company_id,
            OperationalActivity.plan_revision_id == revision_id,
            OperationalActivity.stage_id == stage_id,
        ).limit(1)
    )
    has_milestones = db.scalar(
        select(OperationalMilestone.id).where(
            OperationalMilestone.company_id == company_id,
            OperationalMilestone.plan_revision_id == revision_id,
            OperationalMilestone.stage_id == stage_id,
        ).limit(1)
    )
    if has_activities or has_milestones:
        raise HTTPException(
            status_code=409,
            detail="Remove or reassign the stage's activities and milestones before deleting it.",
        )
    stage_id_value = stage.id
    db.delete(stage)
    _audit(
        db, auth, request, company_id, "operational_work_stage", stage_id_value,
        "operational_work_stage.deleted", {"plan_id": str(plan_id), "revision_id": str(revision_id)},
    )
    db.commit()


@router.get("/activities", response_model=list[ActivityRead])
def list_activities(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    stage_id: UUID | None = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _read_permission(db, auth, company_id, project_id)
    _context(db, company_id, project_id, plan_id, revision_id)
    statement = select(OperationalActivity).where(
        OperationalActivity.company_id == company_id,
        OperationalActivity.project_id == project_id,
        OperationalActivity.plan_revision_id == revision_id,
    )
    if stage_id is not None:
        statement = statement.where(OperationalActivity.stage_id == stage_id)
    return db.scalars(
        statement.order_by(OperationalActivity.sequence_no, OperationalActivity.activity_code)
    ).all()


@router.post("/activities", response_model=ActivityRead, status_code=201)
def create_activity(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    payload: ActivityCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _, _, revision = _context(db, company_id, project_id, plan_id, revision_id, write=True)
    stage = (
        _get_stage(db, company_id, project_id, revision_id, payload.stage_id)
        if payload.stage_id is not None
        else None
    )
    _validate_dates(
        revision, payload.planned_start_date, payload.planned_completion_date,
        parent_start=stage.planned_start_date if stage else None,
        parent_completion=stage.planned_completion_date if stage else None,
    )
    _validate_employee(
        db, company_id, payload.responsible_employee_id,
        payload.planned_start_date or (stage.planned_start_date if stage else None)
        or revision.planned_start_date or date.today(),
        payload.planned_completion_date or (stage.planned_completion_date if stage else None)
        or revision.planned_completion_date,
    )
    _validate_location(
        db, company_id, project_id, revision, payload.project_location_id,
        payload.planned_start_date, payload.planned_completion_date,
    )
    activity = OperationalActivity(
        company_id=company_id,
        project_id=project_id,
        plan_revision_id=revision_id,
        **payload.model_dump(),
    )
    db.add(activity)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "operational_activity", activity.id,
            "operational_activity.created",
            {"plan_id": str(plan_id), "revision_id": str(revision_id),
             "stage_id": str(activity.stage_id) if activity.stage_id else None,
             "activity_code": activity.activity_code},
        )
        db.commit()
        db.refresh(activity)
        return activity
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The activity code or stage relationship conflicts with this plan revision.")
    except Exception:
        db.rollback()
        raise


@router.patch("/activities/{activity_id}", response_model=ActivityRead)
def update_activity(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    activity_id: UUID,
    payload: ActivityUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _, _, revision = _context(db, company_id, project_id, plan_id, revision_id, write=True)
    activity = _get_activity(db, company_id, project_id, revision_id, activity_id, lock=True)
    changes = payload.model_dump(exclude_unset=True)
    for required_field in ("title", "sequence_no"):
        if required_field in changes and changes[required_field] is None:
            raise HTTPException(status_code=422, detail=f"{required_field} cannot be cleared.")
    stage_id = changes.get("stage_id", activity.stage_id)
    if stage_id != activity.stage_id:
        has_milestones = db.scalar(
            select(OperationalMilestone.id).where(
                OperationalMilestone.company_id == company_id,
                OperationalMilestone.plan_revision_id == revision_id,
                OperationalMilestone.activity_id == activity_id,
            ).limit(1)
        )
        if has_milestones:
            raise HTTPException(
                status_code=409,
                detail="Reassign or remove the activity's milestones before changing its parent stage.",
            )
    stage = _get_stage(db, company_id, project_id, revision_id, stage_id) if stage_id else None
    planned_start = changes.get("planned_start_date", activity.planned_start_date)
    planned_completion = changes.get("planned_completion_date", activity.planned_completion_date)
    _validate_dates(
        revision, planned_start, planned_completion,
        parent_start=stage.planned_start_date if stage else None,
        parent_completion=stage.planned_completion_date if stage else None,
    )
    _validate_employee(
        db, company_id, changes.get("responsible_employee_id", activity.responsible_employee_id),
        planned_start or (stage.planned_start_date if stage else None)
        or revision.planned_start_date or date.today(),
        planned_completion or (stage.planned_completion_date if stage else None)
        or revision.planned_completion_date,
    )
    _validate_location(
        db, company_id, project_id, revision,
        changes.get("project_location_id", activity.project_location_id),
        planned_start, planned_completion,
    )
    child_milestones = db.scalars(
        select(OperationalMilestone).where(
            OperationalMilestone.company_id == company_id,
            OperationalMilestone.plan_revision_id == revision_id,
            OperationalMilestone.activity_id == activity_id,
        )
    ).all()
    for child in child_milestones:
        if child.planned_date is not None:
            if planned_start and child.planned_date < planned_start:
                raise HTTPException(status_code=409, detail="The revised activity dates would exclude an existing milestone.")
            if planned_completion and child.planned_date > planned_completion:
                raise HTTPException(status_code=409, detail="The revised activity dates would exclude an existing milestone.")
    changed = {}
    for field, value in changes.items():
        previous = getattr(activity, field)
        if previous != value:
            changed[field] = {"from": str(previous) if previous is not None else None,
                              "to": str(value) if value is not None else None}
            setattr(activity, field, value)
    if not changed:
        return activity
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "operational_activity", activity.id,
            "operational_activity.updated", {"changes": changed},
        )
        db.commit()
        db.refresh(activity)
        return activity
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The activity update conflicts with existing milestones or plan structure.")
    except Exception:
        db.rollback()
        raise


@router.delete("/activities/{activity_id}", status_code=204)
def delete_activity(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    activity_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _context(db, company_id, project_id, plan_id, revision_id, write=True)
    activity = _get_activity(db, company_id, project_id, revision_id, activity_id, lock=True)
    has_milestones = db.scalar(
        select(OperationalMilestone.id).where(
            OperationalMilestone.company_id == company_id,
            OperationalMilestone.plan_revision_id == revision_id,
            OperationalMilestone.activity_id == activity_id,
        ).limit(1)
    )
    if has_milestones:
        raise HTTPException(status_code=409, detail="Remove or reassign the activity's milestones before deleting it.")
    activity_id_value = activity.id
    db.delete(activity)
    _audit(
        db, auth, request, company_id, "operational_activity", activity_id_value,
        "operational_activity.deleted", {"plan_id": str(plan_id), "revision_id": str(revision_id)},
    )
    db.commit()


@router.get("/milestones", response_model=list[MilestoneRead])
def list_milestones(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _read_permission(db, auth, company_id, project_id)
    _context(db, company_id, project_id, plan_id, revision_id)
    return db.scalars(
        select(OperationalMilestone)
        .where(
            OperationalMilestone.company_id == company_id,
            OperationalMilestone.project_id == project_id,
            OperationalMilestone.plan_revision_id == revision_id,
        )
        .order_by(OperationalMilestone.sequence_no, OperationalMilestone.milestone_code)
    ).all()


@router.post("/milestones", response_model=MilestoneRead, status_code=201)
def create_milestone(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    payload: MilestoneCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _, _, revision = _context(db, company_id, project_id, plan_id, revision_id, write=True)
    stage = _get_stage(db, company_id, project_id, revision_id, payload.stage_id) if payload.stage_id else None
    activity = _get_activity(db, company_id, project_id, revision_id, payload.activity_id) if payload.activity_id else None
    stage_id = payload.stage_id
    if activity is not None:
        if stage_id is None:
            stage_id = activity.stage_id
        elif stage_id != activity.stage_id:
            raise HTTPException(
                status_code=409,
                detail="A milestone's stage must match the stage containing its activity.",
            )
        if stage is None and stage_id is not None:
            stage = _get_stage(db, company_id, project_id, revision_id, stage_id)

    if payload.planned_date is not None:
        if revision.planned_start_date and payload.planned_date < revision.planned_start_date:
            raise HTTPException(status_code=422, detail="Milestone cannot precede the plan start.")
        if revision.planned_completion_date and payload.planned_date > revision.planned_completion_date:
            raise HTTPException(status_code=422, detail="Milestone cannot follow the plan completion.")
        if stage and stage.planned_start_date and payload.planned_date < stage.planned_start_date:
            raise HTTPException(status_code=422, detail="Milestone cannot precede its stage.")
        if stage and stage.planned_completion_date and payload.planned_date > stage.planned_completion_date:
            raise HTTPException(status_code=422, detail="Milestone cannot follow its stage.")
        if activity and activity.planned_start_date and payload.planned_date < activity.planned_start_date:
            raise HTTPException(status_code=422, detail="Milestone cannot precede its activity.")
        if activity and activity.planned_completion_date and payload.planned_date > activity.planned_completion_date:
            raise HTTPException(status_code=422, detail="Milestone cannot follow its activity.")

    milestone_effective_date = (
        payload.planned_date
        or (activity.planned_start_date if activity else None)
        or (stage.planned_start_date if stage else None)
        or revision.planned_start_date
        or date.today()
    )
    _validate_employee(
        db, company_id, payload.responsible_employee_id,
        milestone_effective_date, milestone_effective_date,
    )
    milestone = OperationalMilestone(
        company_id=company_id,
        project_id=project_id,
        plan_revision_id=revision_id,
        stage_id=stage_id,
        activity_id=payload.activity_id,
        milestone_code=payload.milestone_code,
        title=payload.title,
        description=payload.description,
        sequence_no=payload.sequence_no,
        responsible_employee_id=payload.responsible_employee_id,
        planned_date=payload.planned_date,
        completion_evidence_requirements=payload.completion_evidence_requirements,
    )
    db.add(milestone)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "operational_milestone", milestone.id,
            "operational_milestone.created",
            {"plan_id": str(plan_id), "revision_id": str(revision_id),
             "stage_id": str(stage_id) if stage_id else None,
             "activity_id": str(payload.activity_id) if payload.activity_id else None,
             "milestone_code": milestone.milestone_code},
        )
        db.commit()
        db.refresh(milestone)
        return milestone
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The milestone code or stage/activity relationship conflicts with this plan revision.")
    except Exception:
        db.rollback()
        raise


@router.patch("/milestones/{milestone_id}", response_model=MilestoneRead)
def update_milestone(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    milestone_id: UUID,
    payload: MilestoneUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _, _, revision = _context(db, company_id, project_id, plan_id, revision_id, write=True)
    milestone = _get_milestone(db, company_id, project_id, revision_id, milestone_id, lock=True)
    changes = payload.model_dump(exclude_unset=True)
    for required_field in ("title", "sequence_no"):
        if required_field in changes and changes[required_field] is None:
            raise HTTPException(status_code=422, detail=f"{required_field} cannot be cleared.")

    stage_id = changes.get("stage_id", milestone.stage_id)
    activity_id = changes.get("activity_id", milestone.activity_id)
    stage = _get_stage(db, company_id, project_id, revision_id, stage_id) if stage_id else None
    activity = _get_activity(db, company_id, project_id, revision_id, activity_id) if activity_id else None
    if activity is not None:
        if stage_id is None:
            stage_id = activity.stage_id
        elif stage_id != activity.stage_id:
            raise HTTPException(
                status_code=409,
                detail="A milestone's stage must match the stage containing its activity.",
            )
        if stage is None and stage_id is not None:
            stage = _get_stage(db, company_id, project_id, revision_id, stage_id)

    planned_date = changes.get("planned_date", milestone.planned_date)
    if planned_date is not None:
        if revision.planned_start_date and planned_date < revision.planned_start_date:
            raise HTTPException(status_code=422, detail="Milestone cannot precede the plan start.")
        if revision.planned_completion_date and planned_date > revision.planned_completion_date:
            raise HTTPException(status_code=422, detail="Milestone cannot follow the plan completion.")
        if stage and stage.planned_start_date and planned_date < stage.planned_start_date:
            raise HTTPException(status_code=422, detail="Milestone cannot precede its stage.")
        if stage and stage.planned_completion_date and planned_date > stage.planned_completion_date:
            raise HTTPException(status_code=422, detail="Milestone cannot follow its stage.")
        if activity and activity.planned_start_date and planned_date < activity.planned_start_date:
            raise HTTPException(status_code=422, detail="Milestone cannot precede its activity.")
        if activity and activity.planned_completion_date and planned_date > activity.planned_completion_date:
            raise HTTPException(status_code=422, detail="Milestone cannot follow its activity.")

    milestone_effective_date = (
        planned_date
        or (activity.planned_start_date if activity else None)
        or (stage.planned_start_date if stage else None)
        or revision.planned_start_date
        or date.today()
    )
    _validate_employee(
        db, company_id, changes.get("responsible_employee_id", milestone.responsible_employee_id),
        milestone_effective_date, milestone_effective_date,
    )
    changes["stage_id"] = stage_id
    changes["activity_id"] = activity_id
    changed = {}
    for field, value in changes.items():
        previous = getattr(milestone, field)
        if previous != value:
            changed[field] = {"from": str(previous) if previous is not None else None,
                              "to": str(value) if value is not None else None}
            setattr(milestone, field, value)
    if not changed:
        return milestone
    try:
        db.flush()
        _audit(
            db, auth, request, company_id, "operational_milestone", milestone.id,
            "operational_milestone.updated", {"changes": changed},
        )
        db.commit()
        db.refresh(milestone)
        return milestone
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The milestone update conflicts with the plan structure.")
    except Exception:
        db.rollback()
        raise


@router.delete("/milestones/{milestone_id}", status_code=204)
def delete_milestone(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    milestone_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    _write_permission(db, auth, company_id, project_id)
    _context(db, company_id, project_id, plan_id, revision_id, write=True)
    milestone = _get_milestone(db, company_id, project_id, revision_id, milestone_id, lock=True)
    milestone_id_value = milestone.id
    db.delete(milestone)
    _audit(
        db, auth, request, company_id, "operational_milestone", milestone_id_value,
        "operational_milestone.deleted", {"plan_id": str(plan_id), "revision_id": str(revision_id)},
    )
    db.commit()
