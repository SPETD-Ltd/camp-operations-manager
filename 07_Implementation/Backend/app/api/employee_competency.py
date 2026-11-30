from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    CompetencyDefinition,
    Employee,
    EmployeeCompetencyAssessment,
)
from app.schemas.employee_competency import (
    EmployeeCompetencyAssessmentCreate,
    EmployeeCompetencyAssessmentRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/employees/{employee_id}/competency-assessments",
    tags=["Employee Competency Evidence"],
)


def _get_employee(db: Session, company_id: UUID, employee_id: UUID, *, lock=False):
    statement = select(Employee).where(
        Employee.id == employee_id,
        Employee.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    employee = db.scalar(statement)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return employee


def _read_assessment(record, definition):
    return EmployeeCompetencyAssessmentRead(
        id=record.id,
        company_id=record.company_id,
        employee_id=record.employee_id,
        competency_definition_id=record.competency_definition_id,
        competency_code=definition.code,
        competency_name=definition.name,
        previous_assessment_id=record.previous_assessment_id,
        assessed_at=record.assessed_at,
        assessment_method=record.assessment_method,
        outcome=record.outcome,
        assessed_level=record.assessed_level,
        observed_conditions=record.observed_conditions,
        findings=record.findings,
        limitations=record.limitations,
        recommended_development=record.recommended_development,
        follow_up_action=record.follow_up_action,
        evidence_summary=record.evidence_summary,
        next_review_date=record.next_review_date,
        assessed_by_user_id=record.assessed_by_user_id,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.get("", response_model=list[EmployeeCompetencyAssessmentRead])
def list_employee_competency_assessments(
    company_id: UUID,
    employee_id: UUID,
    competency_definition_id: UUID | None = Query(default=None),
    include_history: bool = True,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "competency_evidence.read")
    _get_employee(db, company_id, employee_id)

    statement = (
        select(EmployeeCompetencyAssessment, CompetencyDefinition)
        .join(
            CompetencyDefinition,
            and_(
                CompetencyDefinition.id
                == EmployeeCompetencyAssessment.competency_definition_id,
                CompetencyDefinition.company_id
                == EmployeeCompetencyAssessment.company_id,
            ),
        )
        .where(
            EmployeeCompetencyAssessment.company_id == company_id,
            EmployeeCompetencyAssessment.employee_id == employee_id,
        )
        .order_by(
            CompetencyDefinition.code,
            EmployeeCompetencyAssessment.created_at.desc(),
            EmployeeCompetencyAssessment.id.desc(),
        )
    )
    if competency_definition_id is not None:
        statement = statement.where(
            EmployeeCompetencyAssessment.competency_definition_id
            == competency_definition_id
        )

    rows = db.execute(statement).all()
    if not include_history:
        latest_by_competency = {}
        for record, definition in rows:
            latest_by_competency.setdefault(definition.id, (record, definition))
        rows = list(latest_by_competency.values())

    rows = rows[offset:offset + limit]
    return [_read_assessment(record, definition) for record, definition in rows]


@router.post("", response_model=EmployeeCompetencyAssessmentRead, status_code=201)
def record_employee_competency_assessment(
    company_id: UUID,
    employee_id: UUID,
    payload: EmployeeCompetencyAssessmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "competency_evidence.manage")
    employee = _get_employee(db, company_id, employee_id, lock=True)
    if not employee.is_active:
        raise HTTPException(
            status_code=409,
            detail="A new competency assessment cannot be recorded for an inactive employee.",
        )

    definition = db.scalar(
        select(CompetencyDefinition)
        .where(
            CompetencyDefinition.id == payload.competency_definition_id,
            CompetencyDefinition.company_id == company_id,
        )
        .with_for_update()
    )
    if definition is None:
        raise HTTPException(status_code=404, detail="Competency definition not found.")
    if not definition.is_active:
        raise HTTPException(
            status_code=409,
            detail="A retired competency definition cannot be used for a new assessment.",
        )

    assessed_at_utc = payload.assessed_at.astimezone(timezone.utc)
    if assessed_at_utc > datetime.now(timezone.utc):
        raise HTTPException(
            status_code=422,
            detail="An assessment cannot be recorded with a future assessment time.",
        )

    previous = db.scalar(
        select(EmployeeCompetencyAssessment)
        .where(
            EmployeeCompetencyAssessment.company_id == company_id,
            EmployeeCompetencyAssessment.employee_id == employee_id,
            EmployeeCompetencyAssessment.competency_definition_id
            == definition.id,
        )
        .order_by(
            EmployeeCompetencyAssessment.created_at.desc(),
            EmployeeCompetencyAssessment.id.desc(),
        )
        .limit(1)
        .with_for_update()
    )

    assessment = EmployeeCompetencyAssessment(
        company_id=company_id,
        employee_id=employee_id,
        competency_definition_id=definition.id,
        previous_assessment_id=previous.id if previous is not None else None,
        assessed_at=payload.assessed_at,
        assessment_method=payload.assessment_method,
        outcome=payload.outcome,
        assessed_level=payload.assessed_level,
        observed_conditions=payload.observed_conditions,
        findings=payload.findings,
        limitations=payload.limitations,
        recommended_development=payload.recommended_development,
        follow_up_action=payload.follow_up_action,
        evidence_summary=payload.evidence_summary,
        next_review_date=payload.next_review_date,
        assessed_by_user_id=auth.user.id,
    )
    db.add(assessment)

    try:
        db.flush()
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="employee.competency_assessment_recorded",
            entity_type="employee_competency_assessment",
            entity_id=assessment.id,
            details={
                "employee_id": str(employee_id),
                "competency_definition_id": str(definition.id),
                "competency_code": definition.code,
                "previous_assessment_id": (
                    str(previous.id) if previous is not None else None
                ),
                "assessment_method": assessment.assessment_method,
                "outcome": assessment.outcome,
                "assessed_level": assessment.assessed_level,
                "assessed_at": assessment.assessed_at.isoformat(),
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(assessment)
        return _read_assessment(assessment, definition)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The competency assessment conflicts with an existing or incompatible record.",
        )
    except Exception:
        db.rollback()
        raise
