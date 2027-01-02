from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition, CompetencyDefinition, Employee,
    EmployeeCompetencyAssessment, EmployeeOperationalAuthorisation,
    EmployeeAuthorisationEvent,
    OperationalTask, Project, Site, TrainingProgram, TrainingSession,
    TrainingParticipation, TrainingSessionAttendance, SupervisedWorkRecord,
    TrainingProgramEvent, TrainingParticipationEvent,
)
from app.schemas.training import (
    TrainingProgramCreate, TrainingProgramRead,
    TrainingSessionCreate, TrainingSessionRead,
    TrainingParticipationCreate, TrainingParticipationRead,
    TrainingSessionAttendanceCreate, TrainingSessionAttendanceRead,
    SupervisedWorkCreate, SupervisedWorkRead,
    TrainingProgramTransition, TrainingProgramEventRead,
    TrainingParticipationTransition, TrainingParticipationEventRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.services.safety_restrictions import get_overlapping_safety_restrictions
from app.request_context import get_client_ip


router = APIRouter(tags=["Training and Supervised Work"])


def _audit(request, db, auth, company_id, action, entity_type, entity_id, details):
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


def _employee(db: Session, company_id: UUID, employee_id: UUID, *, active=False, lock=False):
    stmt = select(Employee).where(Employee.id == employee_id, Employee.company_id == company_id)
    if lock:
        stmt = stmt.with_for_update()
    employee = db.scalar(stmt)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    if active and not employee.is_active:
        raise HTTPException(status_code=409, detail="The employee is inactive.")
    return employee


def _lock_training_employees(db: Session, company_id: UUID, employee_ids):
    ordered_ids = sorted(set(employee_ids), key=str)
    employees = db.scalars(
        select(Employee)
        .where(
            Employee.company_id == company_id,
            Employee.id.in_(ordered_ids),
        )
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    by_id = {employee.id: employee for employee in employees}
    if len(by_id) != len(ordered_ids):
        raise HTTPException(status_code=404, detail="A supervised-work employee was not found.")
    return by_id


def _require_authorisation_active_for_interval(
    db: Session,
    authorisation: EmployeeOperationalAuthorisation,
    starts_at: datetime,
    ends_at: datetime,
) -> None:
    if authorisation.effective_start_date > starts_at.date():
        raise HTTPException(status_code=409, detail="The supervisor authorisation was not yet effective during the work period.")
    if authorisation.expiry_date is not None and authorisation.expiry_date < ends_at.date():
        raise HTTPException(status_code=409, detail="The supervisor authorisation expired before the work period ended.")

    events = db.scalars(
        select(EmployeeAuthorisationEvent)
        .where(
            EmployeeAuthorisationEvent.company_id == authorisation.company_id,
            EmployeeAuthorisationEvent.authorisation_id == authorisation.id,
            EmployeeAuthorisationEvent.employee_id == authorisation.employee_id,
        )
        .order_by(EmployeeAuthorisationEvent.event_at, EmployeeAuthorisationEvent.id)
    ).all()
    if not events:
        if authorisation.status != "active":
            raise HTTPException(status_code=409, detail="The supervisor authorisation was not active during the work period.")
        return

    status_at_start = "active"
    for event in events:
        if event.event_type == "granted":
            continue
        if event.event_at <= starts_at:
            if event.event_type == "suspended":
                status_at_start = "suspended"
            elif event.event_type == "withdrawn":
                status_at_start = "withdrawn"
            elif event.event_type == "restored":
                status_at_start = "active"
        elif event.event_at <= ends_at and event.event_type in {"suspended", "withdrawn"}:
            raise HTTPException(
                status_code=409,
                detail="The supervisor authorisation was suspended or withdrawn during the work period.",
            )

    if status_at_start != "active":
        raise HTTPException(status_code=409, detail="The supervisor authorisation was not active during the work period.")


def _programme(db: Session, company_id: UUID, programme_id: UUID, *, lock=False):
    stmt = select(TrainingProgram).where(
        TrainingProgram.id == programme_id,
        TrainingProgram.company_id == company_id,
    )
    if lock:
        stmt = stmt.with_for_update()
    programme = db.scalar(stmt)
    if programme is None:
        raise HTTPException(status_code=404, detail="Training programme not found.")
    return programme


@router.get(
    "/companies/{company_id}/training-programmes",
    response_model=list[TrainingProgramRead],
)
def list_training_programmes(
    company_id: UUID,
    status: str | None = Query(default=None, pattern="^(draft|planned|in_progress|completed|cancelled)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.read")
    stmt = select(TrainingProgram).where(TrainingProgram.company_id == company_id)
    if status:
        stmt = stmt.where(TrainingProgram.status == status)
    return db.scalars(stmt.order_by(TrainingProgram.created_at.desc(), TrainingProgram.id).offset(offset).limit(limit)).all()


@router.post(
    "/companies/{company_id}/training-programmes",
    response_model=TrainingProgramRead,
    status_code=201,
)
def create_training_programme(
    company_id: UUID,
    payload: TrainingProgramCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.manage")
    if payload.competency_definition_id is not None:
        definition = db.scalar(select(CompetencyDefinition).where(
            CompetencyDefinition.id == payload.competency_definition_id,
            CompetencyDefinition.company_id == company_id,
            CompetencyDefinition.is_active.is_(True),
        ))
        if definition is None:
            raise HTTPException(status_code=422, detail="The competency definition is unavailable.")
    if payload.responsible_employee_id is not None:
        responsible_employee = _employee(
            db, company_id, payload.responsible_employee_id, active=False, lock=True
        )
        require_employee_employment_interval(
            db,
            responsible_employee,
            payload.planned_start_date or datetime.now(timezone.utc).date(),
            payload.planned_end_date,
            detail="The training programme responsibility dates must fall within the employee's recorded employment period.",
        )
    if payload.status in ("completed", "cancelled"):
        raise HTTPException(status_code=422, detail="A new programme must begin as draft, planned or in progress.")
    programme = TrainingProgram(
        company_id=company_id,
        programme_code=payload.programme_code.strip().upper(),
        programme_name=payload.programme_name,
        description=payload.description,
        category_code=payload.category_code.strip().upper(),
        competency_definition_id=payload.competency_definition_id,
        provider_type=payload.provider_type,
        provider_name=payload.provider_name,
        location_description=payload.location_description,
        planned_start_date=payload.planned_start_date,
        planned_end_date=payload.planned_end_date,
        status=payload.status,
        responsible_employee_id=payload.responsible_employee_id,
        created_by_user_id=auth.user.id,
    )
    db.add(programme)
    try:
        db.flush()
        _audit(request, db, auth, company_id, "training.programme_created", "training_programme", programme.id,
               {"programme_code": programme.programme_code, "provider_type": programme.provider_type})
        db.commit()
        db.refresh(programme)
        return programme
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A programme with this code already exists or a linked record is incompatible.")


@router.get(
    "/companies/{company_id}/training-programmes/{programme_id}/sessions",
    response_model=list[TrainingSessionRead],
)
def list_training_sessions(
    company_id: UUID,
    programme_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.read")
    _programme(db, company_id, programme_id)
    return db.scalars(select(TrainingSession).where(
        TrainingSession.company_id == company_id,
        TrainingSession.programme_id == programme_id,
    ).order_by(TrainingSession.starts_at, TrainingSession.id).offset(offset).limit(limit)).all()


@router.post(
    "/companies/{company_id}/training-programmes/{programme_id}/sessions",
    response_model=TrainingSessionRead,
    status_code=201,
)
def create_training_session(
    company_id: UUID,
    programme_id: UUID,
    payload: TrainingSessionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.manage")
    programme = _programme(db, company_id, programme_id, lock=True)
    if programme.status in ("completed", "cancelled"):
        raise HTTPException(status_code=409, detail="Sessions cannot be added to a completed or cancelled programme.")
    if programme.planned_start_date and payload.starts_at.date() < programme.planned_start_date:
        raise HTTPException(status_code=422, detail="Session starts before the programme date range.")
    if programme.planned_end_date and payload.ends_at.date() > programme.planned_end_date:
        raise HTTPException(status_code=422, detail="Session ends after the programme date range.")
    start = payload.starts_at.astimezone(timezone.utc)
    end = payload.ends_at.astimezone(timezone.utc)
    if payload.trainer_employee_id is not None:
        trainer = _employee(db, company_id, payload.trainer_employee_id, active=False, lock=True)
        require_employee_employment_interval(
            db,
            trainer,
            start.date(),
            end.date(),
            detail="The trainer must be employed for the full training session.",
        )
    session = TrainingSession(
        company_id=company_id,
        programme_id=programme_id,
        starts_at=start,
        ends_at=end,
        duration_minutes=payload.duration_minutes,
        location_description=payload.location_description,
        trainer_employee_id=payload.trainer_employee_id,
        external_trainer_name=payload.external_trainer_name,
        subject=payload.subject,
        practical_activities=payload.practical_activities,
        session_notes=payload.session_notes,
        created_by_user_id=auth.user.id,
    )
    db.add(session)
    try:
        db.flush()
        _audit(request, db, auth, company_id, "training.session_created", "training_session", session.id,
               {"programme_id": str(programme_id), "subject": session.subject})
        db.commit()
        db.refresh(session)
        return session
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The session conflicts with its programme or trainer record.")


@router.get(
    "/companies/{company_id}/training-programmes/{programme_id}/participations",
    response_model=list[TrainingParticipationRead],
)
def list_training_participations(
    company_id: UUID,
    programme_id: UUID,
    participation_status: str | None = Query(default=None, pattern="^(enrolled|completed|unsuccessful|withdrawn)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.read")
    _programme(db, company_id, programme_id)
    stmt = select(TrainingParticipation).where(
        TrainingParticipation.company_id == company_id,
        TrainingParticipation.programme_id == programme_id,
    )
    if participation_status:
        stmt = stmt.where(TrainingParticipation.participation_status == participation_status)
    return db.scalars(stmt.order_by(TrainingParticipation.enrolled_on.desc(), TrainingParticipation.id).offset(offset).limit(limit)).all()


@router.post(
    "/companies/{company_id}/training-programmes/{programme_id}/participations",
    response_model=TrainingParticipationRead,
    status_code=201,
)
def create_training_participation(
    company_id: UUID,
    programme_id: UUID,
    payload: TrainingParticipationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.manage")
    programme = _programme(db, company_id, programme_id, lock=True)
    if programme.status in ("completed", "cancelled"):
        raise HTTPException(status_code=409, detail="Participants cannot be added to a completed or cancelled programme.")
    employee = _employee(db, company_id, payload.employee_id, active=False, lock=True)
    require_employee_employment_on(
        db,
        employee,
        payload.enrolled_on,
        detail="The participant must be employed on the enrolment date.",
    )
    if payload.practical_assessment_id is not None:
        assessment = db.scalar(select(EmployeeCompetencyAssessment).where(
            EmployeeCompetencyAssessment.id == payload.practical_assessment_id,
            EmployeeCompetencyAssessment.company_id == company_id,
            EmployeeCompetencyAssessment.employee_id == employee.id,
        ))
        if assessment is None:
            raise HTTPException(status_code=422, detail="The practical assessment must belong to this employee and company.")
    if payload.participation_status in ("completed", "unsuccessful") and not payload.training_outcome:
        raise HTTPException(status_code=422, detail="A completed or unsuccessful participation requires an outcome.")
    participation = TrainingParticipation(
        company_id=company_id,
        programme_id=programme_id,
        employee_id=employee.id,
        enrolled_on=payload.enrolled_on,
        participation_status=payload.participation_status,
        training_outcome=payload.training_outcome,
        practical_assessment_id=payload.practical_assessment_id,
        comments=payload.comments,
        recorded_by_user_id=auth.user.id,
    )
    db.add(participation)
    try:
        db.flush()
        _audit(request, db, auth, company_id, "training.participant_enrolled", "training_participation", participation.id,
               {"programme_id": str(programme_id), "employee_id": str(employee.id), "status": participation.participation_status})
        db.commit()
        db.refresh(participation)
        return participation
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The employee is already enrolled or a linked record is incompatible.")


@router.get(
    "/companies/{company_id}/training-sessions/{session_id}/attendance",
    response_model=list[TrainingSessionAttendanceRead],
)
def list_training_session_attendance(
    company_id: UUID,
    session_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.read")
    session = db.scalar(select(TrainingSession).where(
        TrainingSession.id == session_id,
        TrainingSession.company_id == company_id,
    ))
    if session is None:
        raise HTTPException(status_code=404, detail="Training session not found.")
    return db.scalars(select(TrainingSessionAttendance).where(
        TrainingSessionAttendance.company_id == company_id,
        TrainingSessionAttendance.session_id == session_id,
    ).order_by(TrainingSessionAttendance.created_at, TrainingSessionAttendance.id)).all()


@router.post(
    "/companies/{company_id}/training-sessions/{session_id}/attendance",
    response_model=TrainingSessionAttendanceRead,
    status_code=201,
)
def record_training_session_attendance(
    company_id: UUID,
    session_id: UUID,
    payload: TrainingSessionAttendanceCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.manage")
    session = db.scalar(select(TrainingSession).where(
        TrainingSession.id == session_id,
        TrainingSession.company_id == company_id,
    ).with_for_update())
    if session is None:
        raise HTTPException(status_code=404, detail="Training session not found.")
    participation = db.scalar(select(TrainingParticipation).where(
        TrainingParticipation.id == payload.participation_id,
        TrainingParticipation.company_id == company_id,
        TrainingParticipation.programme_id == session.programme_id,
    ))
    if participation is None:
        raise HTTPException(status_code=422, detail="The participant must be enrolled in this session's programme.")
    if participation.participation_status == "withdrawn":
        raise HTTPException(status_code=409, detail="A withdrawn participant cannot receive session attendance.")
    participant = _employee(
        db, company_id, participation.employee_id, active=False, lock=True
    )
    require_employee_employment_interval(
        db,
        participant,
        session.starts_at.date(),
        session.ends_at.date(),
        detail="The participant must be employed for the full recorded training session.",
    )
    if session.ends_at > datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="Attendance can only be recorded after the session has ended.")
    attendance = TrainingSessionAttendance(
        company_id=company_id,
        programme_id=session.programme_id,
        session_id=session.id,
        participation_id=participation.id,
        attendance_status=payload.attendance_status,
        attendance_notes=payload.attendance_notes,
        recorded_by_user_id=auth.user.id,
    )
    db.add(attendance)
    try:
        db.flush()
        _audit(request, db, auth, company_id, "training.session_attendance_recorded", "training_session_attendance", attendance.id,
               {"session_id": str(session.id), "participation_id": str(participation.id), "attendance_status": attendance.attendance_status})
        db.commit()
        db.refresh(attendance)
        return attendance
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Attendance for this participant and session already exists.")


@router.get(
    "/companies/{company_id}/supervised-work",
    response_model=list[SupervisedWorkRead],
)
def list_supervised_work(
    company_id: UUID,
    trainee_employee_id: UUID | None = None,
    project_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.read")
    stmt = select(SupervisedWorkRecord).where(SupervisedWorkRecord.company_id == company_id)
    if trainee_employee_id:
        stmt = stmt.where(SupervisedWorkRecord.trainee_employee_id == trainee_employee_id)
    if project_id:
        stmt = stmt.where(SupervisedWorkRecord.project_id == project_id)
    return db.scalars(stmt.order_by(SupervisedWorkRecord.starts_at.desc(), SupervisedWorkRecord.id).offset(offset).limit(limit)).all()


@router.post(
    "/companies/{company_id}/supervised-work",
    response_model=SupervisedWorkRead,
    status_code=201,
)
def create_supervised_work(
    company_id: UUID,
    payload: SupervisedWorkCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.manage")
    if payload.trainee_employee_id == payload.supervisor_employee_id:
        raise HTTPException(status_code=422, detail="A trainee cannot supervise their own practical work.")
    locked_employees = _lock_training_employees(
        db,
        company_id,
        (payload.trainee_employee_id, payload.supervisor_employee_id),
    )
    trainee = locked_employees[payload.trainee_employee_id]
    supervisor = locked_employees[payload.supervisor_employee_id]
    starts_at = payload.starts_at.astimezone(timezone.utc)
    ends_at = payload.ends_at.astimezone(timezone.utc)
    now = datetime.now(timezone.utc)
    require_employee_employment_interval(
        db, trainee, starts_at.date(), ends_at.date(),
        detail="The trainee must be employed for the full supervised-work period.",
    )
    require_employee_employment_interval(
        db, supervisor, starts_at.date(), ends_at.date(),
        detail="The supervisor must be employed for the full supervised-work period.",
    )
    if ends_at > now:
        raise HTTPException(status_code=422, detail="Supervised practical work must be recorded after it has occurred.")
    authorisation = db.scalar(
        select(EmployeeOperationalAuthorisation)
        .where(
            EmployeeOperationalAuthorisation.id == payload.supervisor_authorisation_id,
            EmployeeOperationalAuthorisation.company_id == company_id,
            EmployeeOperationalAuthorisation.employee_id == supervisor.id,
        )
        .with_for_update()
    )
    if authorisation is None:
        raise HTTPException(status_code=422, detail="The supervisor authorisation must belong to the nominated supervisor.")
    work_date = starts_at.date()
    work_end_date = ends_at.date()
    definition = db.scalar(select(AuthorisationDefinition).where(
        AuthorisationDefinition.id == authorisation.authorisation_definition_id,
        AuthorisationDefinition.company_id == company_id,
    ))
    if definition is None or not definition.is_active:
        raise HTTPException(status_code=409, detail="The supervisor authorisation definition is not active.")
    _require_authorisation_active_for_interval(db, authorisation, starts_at, ends_at)
    restrictions = get_overlapping_safety_restrictions(
        db,
        company_id,
        starts_at,
        ends_at,
        target_restriction_types=[
            ("employee", trainee.id, ("employee_task_restricted", "activity_suspended")),
            ("employee", supervisor.id, ("employee_task_restricted", "activity_suspended")),
        ],
        scope_code=payload.activity_code,
        for_update=True,
        limit=1,
    )
    if restrictions:
        raise HTTPException(
            status_code=409,
            detail="An effective safety restriction prevents the trainee or supervisor from participating in this supervised work.",
        )
    if definition.scope_type == "activity" and authorisation.scope_code != payload.activity_code:
        raise HTTPException(status_code=422, detail="The supervisor authorisation does not cover this activity.")
    if definition.scope_type == "site" and (payload.site_id is None or authorisation.site_id != payload.site_id):
        raise HTTPException(status_code=422, detail="The supervisor authorisation does not cover this site.")
    if definition.scope_type == "project" and (payload.project_id is None or authorisation.project_id != payload.project_id):
        raise HTTPException(status_code=422, detail="The supervisor authorisation does not cover this project.")
    if definition.scope_type == "equipment_type":
        raise HTTPException(status_code=422, detail="Equipment-type supervision requires the DM-004 equipment classification and is not yet supported.")
    if payload.project_id is not None:
        project = db.scalar(select(Project).where(Project.id == payload.project_id, Project.company_id == company_id))
        if project is None:
            raise HTTPException(status_code=422, detail="The project does not belong to this company.")
    if payload.site_id is not None:
        site = db.scalar(select(Site).where(Site.id == payload.site_id, Site.company_id == company_id))
        if site is None:
            raise HTTPException(status_code=422, detail="The site does not belong to this company.")
    if payload.task_id is not None:
        task = db.scalar(select(OperationalTask).where(
            OperationalTask.id == payload.task_id,
            OperationalTask.company_id == company_id,
            OperationalTask.project_id == payload.project_id,
        ))
        if task is None:
            raise HTTPException(status_code=422, detail="The task must belong to the selected project and company.")
    if payload.competency_definition_id is not None:
        competency = db.scalar(select(CompetencyDefinition).where(
            CompetencyDefinition.id == payload.competency_definition_id,
            CompetencyDefinition.company_id == company_id,
        ))
        if competency is None:
            raise HTTPException(status_code=422, detail="The competency definition does not belong to this company.")
    if payload.programme_id is not None:
        programme = _programme(db, company_id, payload.programme_id)
        participation = db.scalar(select(TrainingParticipation).where(
            TrainingParticipation.id == payload.participation_id,
            TrainingParticipation.company_id == company_id,
            TrainingParticipation.programme_id == programme.id,
            TrainingParticipation.employee_id == trainee.id,
        ))
        if participation is None:
            raise HTTPException(status_code=422, detail="The participation must belong to the trainee and selected programme.")
    record = SupervisedWorkRecord(
        company_id=company_id,
        trainee_employee_id=trainee.id,
        supervisor_employee_id=supervisor.id,
        supervisor_authorisation_id=authorisation.id,
        activity_code=payload.activity_code,
        activity_description=payload.activity_description,
        project_id=payload.project_id,
        site_id=payload.site_id,
        task_id=payload.task_id,
        programme_id=payload.programme_id,
        participation_id=payload.participation_id,
        competency_definition_id=payload.competency_definition_id,
        starts_at=starts_at,
        ends_at=ends_at,
        duration_minutes=payload.duration_minutes,
        direct_supervision_confirmed=True,
        work_performed=payload.work_performed,
        observations=payload.observations,
        issues_encountered=payload.issues_encountered,
        training_outcome=payload.training_outcome,
        follow_up_requirements=payload.follow_up_requirements,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    try:
        db.flush()
        _audit(request, db, auth, company_id, "training.supervised_work_recorded", "supervised_work_record", record.id,
               {"trainee_employee_id": str(trainee.id), "supervisor_employee_id": str(supervisor.id),
                "activity_code": record.activity_code, "supervisor_authorisation_id": str(authorisation.id),
                "training_outcome": record.training_outcome})
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The supervised-work record conflicts with a linked company, project, task or programme record.")


@router.post(
    "/companies/{company_id}/training-programmes/{programme_id}/status",
    response_model=TrainingProgramRead,
)
def transition_training_programme(
    company_id: UUID,
    programme_id: UUID,
    payload: TrainingProgramTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.manage")
    programme = _programme(db, company_id, programme_id, lock=True)
    allowed = {
        "draft": {"planned", "cancelled"},
        "planned": {"in_progress", "cancelled"},
        "in_progress": {"completed", "cancelled"},
    }
    if payload.new_status not in allowed.get(programme.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"Training programme cannot transition from {programme.status} to {payload.new_status}.",
        )

    now = datetime.now(timezone.utc)
    if payload.new_status == "completed":
        session_count = db.scalar(select(func.count()).select_from(TrainingSession).where(
            TrainingSession.company_id == company_id,
            TrainingSession.programme_id == programme_id,
        ))
        if not session_count:
            raise HTTPException(status_code=409, detail="A programme requires at least one session before completion.")
        future_session = db.scalar(select(TrainingSession.id).where(
            TrainingSession.company_id == company_id,
            TrainingSession.programme_id == programme_id,
            TrainingSession.ends_at > now,
        ).limit(1))
        if future_session is not None:
            raise HTTPException(status_code=409, detail="A programme cannot be completed while a session is still in progress or scheduled.")
        enrolled = db.scalar(select(TrainingParticipation.id).where(
            TrainingParticipation.company_id == company_id,
            TrainingParticipation.programme_id == programme_id,
            TrainingParticipation.participation_status == "enrolled",
        ).limit(1))
        if enrolled is not None:
            raise HTTPException(status_code=409, detail="Every participant must have a final outcome or withdrawal before programme completion.")

    previous_status = programme.status
    event = TrainingProgramEvent(
        company_id=company_id,
        programme_id=programme_id,
        previous_status=previous_status,
        new_status=payload.new_status,
        reason=payload.reason,
        event_at=now,
        actor_user_id=auth.user.id,
    )
    programme.status = payload.new_status
    db.add(event)
    try:
        db.flush()
        _audit(
            request, db, auth, company_id,
            "training.programme_status_changed", "training_programme", programme.id,
            {"previous_status": previous_status, "new_status": programme.status, "reason": payload.reason},
        )
        db.commit()
        db.refresh(programme)
        return programme
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/training-programmes/{programme_id}/history",
    response_model=list[TrainingProgramEventRead],
)
def list_training_programme_history(
    company_id: UUID,
    programme_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.read")
    _programme(db, company_id, programme_id)
    return db.scalars(select(TrainingProgramEvent).where(
        TrainingProgramEvent.company_id == company_id,
        TrainingProgramEvent.programme_id == programme_id,
    ).order_by(TrainingProgramEvent.event_at, TrainingProgramEvent.id)).all()


@router.post(
    "/companies/{company_id}/training-programmes/{programme_id}/participations/{participation_id}/status",
    response_model=TrainingParticipationRead,
)
def transition_training_participation(
    company_id: UUID,
    programme_id: UUID,
    participation_id: UUID,
    payload: TrainingParticipationTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.manage")
    programme = _programme(db, company_id, programme_id, lock=True)
    if programme.status in ("completed", "cancelled"):
        raise HTTPException(status_code=409, detail="Participation cannot change after programme completion or cancellation.")
    participation = db.scalar(select(TrainingParticipation).where(
        TrainingParticipation.id == participation_id,
        TrainingParticipation.company_id == company_id,
        TrainingParticipation.programme_id == programme_id,
    ).with_for_update())
    if participation is None:
        raise HTTPException(status_code=404, detail="Training participation not found.")
    if participation.participation_status != "enrolled":
        raise HTTPException(status_code=409, detail="Only an enrolled participant can receive a final outcome or withdrawal.")

    if payload.new_status == "completed":
        attended = db.scalar(select(TrainingSessionAttendance.id).where(
            TrainingSessionAttendance.company_id == company_id,
            TrainingSessionAttendance.participation_id == participation.id,
            TrainingSessionAttendance.attendance_status.in_(("attended", "partially_attended")),
        ).limit(1))
        if attended is None:
            raise HTTPException(status_code=409, detail="A participant must have attended at least one session before being marked completed.")
    elif payload.new_status == "unsuccessful":
        attendance = db.scalar(select(TrainingSessionAttendance.id).where(
            TrainingSessionAttendance.company_id == company_id,
            TrainingSessionAttendance.participation_id == participation.id,
        ).limit(1))
        if attendance is None:
            raise HTTPException(status_code=409, detail="An attendance record is required before recording an unsuccessful outcome.")

    now = datetime.now(timezone.utc)
    event = TrainingParticipationEvent(
        company_id=company_id,
        participation_id=participation.id,
        previous_status=participation.participation_status,
        new_status=payload.new_status,
        training_outcome=payload.training_outcome,
        reason=payload.reason,
        event_at=now,
        actor_user_id=auth.user.id,
    )
    participation.participation_status = payload.new_status
    participation.training_outcome = payload.training_outcome
    db.add(event)
    try:
        db.flush()
        _audit(
            request, db, auth, company_id,
            "training.participation_status_changed", "training_participation", participation.id,
            {"programme_id": str(programme_id), "employee_id": str(participation.employee_id),
             "previous_status": "enrolled", "new_status": payload.new_status,
             "reason": payload.reason},
        )
        db.commit()
        db.refresh(participation)
        return participation
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/training-programmes/{programme_id}/participations/{participation_id}/history",
    response_model=list[TrainingParticipationEventRead],
)
def list_training_participation_history(
    company_id: UUID,
    programme_id: UUID,
    participation_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "training_records.read")
    _programme(db, company_id, programme_id)
    participation = db.scalar(select(TrainingParticipation).where(
        TrainingParticipation.id == participation_id,
        TrainingParticipation.company_id == company_id,
        TrainingParticipation.programme_id == programme_id,
    ))
    if participation is None:
        raise HTTPException(status_code=404, detail="Training participation not found.")
    return db.scalars(select(TrainingParticipationEvent).where(
        TrainingParticipationEvent.company_id == company_id,
        TrainingParticipationEvent.participation_id == participation_id,
    ).order_by(TrainingParticipationEvent.event_at, TrainingParticipationEvent.id)).all()
