import uuid
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from starlette.requests import Request
from sqlalchemy import delete, select, text

from app.api import employment as employment_api
from app.api import employees as employees_api
from app.database import SessionLocal
from app.models import (
    Company,
    CompanyMembership,
    Employee,
    AuthorisationDefinition,
    EmployeeOperationalAuthorisation,
    EmployeeAuthorisationEvent,
    EmploymentAssignment,
    EmploymentPeriod,
    EmploymentStatusEvent,
    MachineryCategory,
    MachineryType,
    MachineryAsset,
    MachineryOperatorAssignment,
    MachineryRepair,
    MachineryRepairAssignment,
    MachineryDefect,
    OperationalTask,
    OperationalPlan,
    OperationalPlanRevision,
    OperationalWorkStage,
    OperationalActivity,
    OperationalMilestone,
    Project,
    ProjectTeamAppointment,
    SafetyHazard,
    InventoryItem,
    InventoryToolAsset,
    SafetyIncident,
    SafetyIncidentAction,
    TrainingProgram,
    TrainingSession,
    TrainingParticipation,
    TrainingSessionAttendance,
    SupervisedWorkRecord,
    SyncOutboxEvent,
    Position,
    Site,
    User,
)
from app.services.employment_eligibility import (
    employee_is_employed_for_interval,
    employee_is_employed_on,
)
from app.schemas.employment import (
    EmploymentStatusClose,
    EmploymentStatusEventHistoryRead,
)


@pytest.fixture
def employment_case():
    suffix = uuid.uuid4().hex[:12]
    company = Company(code=f"LIF-{suffix}", name="Employment Lifecycle API Test")
    user = User(
        username=f"employment_api_{suffix}",
        password_hash="test-only-password-hash",
    )
    with SessionLocal() as db:
        db.add_all([company, user])
        db.flush()
        membership = CompanyMembership(user_id=user.id, company_id=company.id)
        employee = Employee(
            company_id=company.id,
            employee_number=f"LIF-{suffix}",
            first_name="Lifecycle",
            last_name="Test",
        )
        site = Site(company_id=company.id, code=f"LIF-S-{suffix}", name="Test Site")
        position = Position(
            company_id=company.id,
            code=f"LIF-P-{suffix}",
            name="Test Position",
        )
        db.add_all([membership, employee, site, position])
        db.flush()
        machinery_category = MachineryCategory(
            company_id=company.id,
            code=f"LIF-MC-{suffix.upper()}",
            name="Lifecycle Test Machinery",
            created_by_user_id=user.id,
        )
        db.add(machinery_category)
        db.flush()
        machinery_type = MachineryType(
            company_id=company.id,
            category_id=machinery_category.id,
            code=f"LIF-MT-{suffix.upper()}",
            name="Lifecycle Test Machinery Type",
            meter_type="none",
            created_by_user_id=user.id,
        )
        db.add(machinery_type)
        db.flush()
        machinery_asset = MachineryAsset(
            company_id=company.id,
            asset_code=f"LIF-MA-{suffix.upper()}",
            name="Lifecycle Test Asset",
            machinery_type_id=machinery_type.id,
            created_by_user_id=user.id,
        )
        db.add(machinery_asset)
        db.flush()
        period = EmploymentPeriod(
            company_id=company.id,
            employee_id=employee.id,
            start_date=date(2020, 1, 1),
        )
        assignment = EmploymentAssignment(
            company_id=company.id,
            employee_id=employee.id,
            site_id=site.id,
            position_id=position.id,
            start_date=date(2020, 1, 1),
        )
        db.add_all([period, assignment])
        db.commit()
        ids = {
            "company_id": company.id,
            "user_id": user.id,
            "employee_id": employee.id,
            "period_id": period.id,
            "assignment_id": assignment.id,
            "machinery_asset_id": machinery_asset.id,
            "machinery_type_id": machinery_type.id,
            "machinery_category_id": machinery_category.id,
        }

    yield ids

    with SessionLocal() as db:
        db.execute(text(
            "ALTER TABLE employment_status_events DISABLE TRIGGER USER"
        ))
        db.execute(delete(EmploymentStatusEvent).where(
            EmploymentStatusEvent.company_id == ids["company_id"]
        ))
        db.execute(text(
            "ALTER TABLE employment_status_events ENABLE TRIGGER USER"
        ))
        db.execute(text(
            "ALTER TABLE employment_periods DISABLE TRIGGER USER"
        ))
        db.execute(delete(EmploymentPeriod).where(
            EmploymentPeriod.company_id == ids["company_id"]
        ))
        db.execute(text(
            "ALTER TABLE employment_periods ENABLE TRIGGER USER"
        ))
        db.execute(delete(MachineryOperatorAssignment).where(
            MachineryOperatorAssignment.company_id == ids["company_id"]
        ))
        db.execute(delete(MachineryRepairAssignment).where(
            MachineryRepairAssignment.company_id == ids["company_id"]
        ))
        db.execute(delete(MachineryDefect).where(
            MachineryDefect.company_id == ids["company_id"]
        ))
        db.execute(delete(MachineryRepair).where(
            MachineryRepair.company_id == ids["company_id"]
        ))
        db.execute(text(
            "ALTER TABLE inventory_tool_assets DISABLE TRIGGER USER"
        ))
        try:
            db.execute(delete(InventoryToolAsset).where(
                InventoryToolAsset.company_id == ids["company_id"]
            ))
        finally:
            db.execute(text(
                "ALTER TABLE inventory_tool_assets ENABLE TRIGGER USER"
            ))
        db.execute(delete(InventoryItem).where(
            InventoryItem.company_id == ids["company_id"]
        ))
        db.execute(delete(SupervisedWorkRecord).where(
            SupervisedWorkRecord.company_id == ids["company_id"]
        ))
        db.execute(delete(TrainingSessionAttendance).where(
            TrainingSessionAttendance.company_id == ids["company_id"]
        ))
        db.execute(delete(TrainingParticipation).where(
            TrainingParticipation.company_id == ids["company_id"]
        ))
        db.execute(delete(TrainingSession).where(
            TrainingSession.company_id == ids["company_id"]
        ))
        db.execute(delete(TrainingProgram).where(
            TrainingProgram.company_id == ids["company_id"]
        ))
        db.execute(text(
            "ALTER TABLE employee_authorisation_events DISABLE TRIGGER USER"
        ))
        try:
            db.execute(delete(EmployeeAuthorisationEvent).where(
                EmployeeAuthorisationEvent.company_id == ids["company_id"]
            ))
        finally:
            db.execute(text(
                "ALTER TABLE employee_authorisation_events ENABLE TRIGGER USER"
            ))
        db.execute(delete(EmployeeOperationalAuthorisation).where(
            EmployeeOperationalAuthorisation.company_id == ids["company_id"]
        ))
        db.execute(delete(AuthorisationDefinition).where(
            AuthorisationDefinition.company_id == ids["company_id"]
        ))
        db.execute(delete(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == ids["company_id"]
        ))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == ids["company_id"]
        ))
        db.execute(delete(SafetyHazard).where(
            SafetyHazard.company_id == ids["company_id"]
        ))
        db.execute(delete(ProjectTeamAppointment).where(
            ProjectTeamAppointment.company_id == ids["company_id"]
        ))
        db.execute(text(
            "ALTER TABLE operational_task_assignment_history DISABLE TRIGGER USER"
        ))
        db.execute(text(
            "ALTER TABLE operational_task_status_history DISABLE TRIGGER USER"
        ))
        try:
            db.execute(delete(OperationalTask).where(
                OperationalTask.company_id == ids["company_id"]
            ))
        finally:
            db.execute(text(
                "ALTER TABLE operational_task_assignment_history ENABLE TRIGGER USER"
            ))
            db.execute(text(
                "ALTER TABLE operational_task_status_history ENABLE TRIGGER USER"
            ))
        db.execute(delete(OperationalMilestone).where(
            OperationalMilestone.company_id == ids["company_id"]
        ))
        db.execute(delete(OperationalActivity).where(
            OperationalActivity.company_id == ids["company_id"]
        ))
        db.execute(delete(OperationalWorkStage).where(
            OperationalWorkStage.company_id == ids["company_id"]
        ))
        db.execute(text(
            "ALTER TABLE operational_plan_revisions DISABLE TRIGGER USER"
        ))
        try:
            db.execute(delete(OperationalPlanRevision).where(
                OperationalPlanRevision.company_id == ids["company_id"]
            ))
        finally:
            db.execute(text(
                "ALTER TABLE operational_plan_revisions ENABLE TRIGGER USER"
            ))
        db.execute(delete(OperationalPlan).where(
            OperationalPlan.company_id == ids["company_id"]
        ))
        db.execute(text(
            "ALTER TABLE project_priority_history DISABLE TRIGGER USER"
        ))
        db.execute(text(
            "ALTER TABLE project_status_history DISABLE TRIGGER USER"
        ))
        try:
            db.execute(delete(Project).where(
                Project.company_id == ids["company_id"]
            ))
        finally:
            db.execute(text(
                "ALTER TABLE project_priority_history ENABLE TRIGGER USER"
            ))
            db.execute(text(
                "ALTER TABLE project_status_history ENABLE TRIGGER USER"
            ))
        db.execute(delete(EmploymentAssignment).where(
            EmploymentAssignment.company_id == ids["company_id"]
        ))
        db.execute(delete(MachineryAsset).where(
            MachineryAsset.company_id == ids["company_id"]
        ))
        db.execute(delete(MachineryType).where(
            MachineryType.company_id == ids["company_id"]
        ))
        db.execute(delete(MachineryCategory).where(
            MachineryCategory.company_id == ids["company_id"]
        ))
        # Lifecycle changes append durable outbox rows. Remove this test company's
        # rows before deleting the membership referenced by their actor identity.
        db.execute(delete(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == ids["company_id"]
        ))
        db.execute(delete(Employee).where(Employee.id == ids["employee_id"]))
        db.execute(delete(Position).where(Position.company_id == ids["company_id"]))
        db.execute(delete(Site).where(Site.company_id == ids["company_id"]))
        db.execute(delete(CompanyMembership).where(
            CompanyMembership.company_id == ids["company_id"]
        ))
        db.execute(delete(User).where(User.id == ids["user_id"]))
        db.execute(delete(Company).where(Company.id == ids["company_id"]))
        db.commit()


@pytest.fixture
def employment_api_stubs(monkeypatch):
    calls = []

    def allow_company_permission(db, auth, company_id, permission):
        calls.append((company_id, permission))

    monkeypatch.setattr(
        employment_api, "require_company_permission", allow_company_permission
    )
    monkeypatch.setattr(employment_api, "record_audit_event", lambda *a, **k: None)
    monkeypatch.setattr(
        employment_api, "record_employee_sync_event", lambda *a, **k: None
    )
    monkeypatch.setattr(
        employment_api, "record_employment_assignment_sync_event",
        lambda *a, **k: None,
    )
    monkeypatch.setattr(
        employment_api, "record_employment_period_sync_event",
        lambda *a, **k: None,
    )
    monkeypatch.setattr(
        employment_api, "record_employment_status_event_sync_event",
        lambda *a, **k: None,
    )
    return calls


def _request():
    return Request({
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/v1/employees/test/employment-periods/close",
        "raw_path": b"/api/v1/employees/test/employment-periods/close",
        "query_string": b"",
        "headers": [],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    })


def _auth(user_id):
    return SimpleNamespace(user=SimpleNamespace(id=user_id))


def test_close_employment_period_closes_assignments_and_records_status(
    employment_case, employment_api_stubs
):
    ids = employment_case
    payload = EmploymentStatusClose(
        status="dismissed",
        effective_date=date.today(),
        reason="Formal termination decision",
    )

    with SessionLocal() as db:
        result = employment_api.close_employment_period(
            ids["employee_id"], payload, _request(), db, _auth(ids["user_id"])
        )
        assert result["employee"].is_active is False
        assert result["employment_period"].status == "dismissed"
        assert result["employment_period"].end_date == payload.effective_date
        assert result["employment_period"].status_changed_by_user_id == ids["user_id"]
        assert result["event"].event_type == "dismissed"
        assert result["event"].from_status == "active"
        assert result["event"].to_status == "dismissed"
        assert result["event"].reason == payload.reason

        assignment = db.get(EmploymentAssignment, ids["assignment_id"])
        assert assignment.end_date == payload.effective_date

    assert [permission for _, permission in employment_api_stubs] == [
        "employment.manage",
        "assignments.manage",
    ]


def test_close_employment_period_refuses_future_assignment(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        site = db.scalar(select(Site).where(Site.company_id == ids["company_id"]))
        position = db.scalar(
            select(Position).where(Position.company_id == ids["company_id"])
        )
        future_assignment = EmploymentAssignment(
            company_id=ids["company_id"],
            employee_id=ids["employee_id"],
            site_id=site.id,
            position_id=position.id,
            start_date=date(2099, 1, 1),
        )
        db.add(future_assignment)
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        db.rollback()

    with SessionLocal() as db:
        period = db.get(EmploymentPeriod, ids["period_id"])
        employee = db.get(Employee, ids["employee_id"])
        assert period.status == "active"
        assert employee.is_active is True


def test_close_employment_period_refuses_open_machinery_operator_assignment(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        db.add(
            MachineryOperatorAssignment(
                company_id=ids["company_id"],
                machinery_asset_id=ids["machinery_asset_id"],
                employee_id=ids["employee_id"],
                assignment_type="independent",
                start_at=datetime.now(timezone.utc) - timedelta(hours=2),
                end_at=None,
                assigned_by_user_id=ids["user_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "machinery operator assignment" in exc.value.detail.lower()
        db.rollback()

    with SessionLocal() as db:
        period = db.get(EmploymentPeriod, ids["period_id"])
        employee = db.get(Employee, ids["employee_id"])
        assert period.status == "active"
        assert employee.is_active is True


def test_close_employment_period_refuses_open_machinery_repair_assignment(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        repair = MachineryRepair(
            company_id=ids["company_id"],
            machinery_asset_id=ids["machinery_asset_id"],
            repair_code=f"LIF-REPAIR-{uuid.uuid4().hex[:10].upper()}",
            created_by_user_id=ids["user_id"],
        )
        db.add(repair)
        db.flush()
        db.add(
            MachineryRepairAssignment(
                company_id=ids["company_id"],
                repair_id=repair.id,
                employee_id=ids["employee_id"],
                assigned_by_user_id=ids["user_id"],
                assigned_at=datetime.now(timezone.utc) - timedelta(hours=2),
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "machinery repair assignment" in exc.value.detail.lower()
        db.rollback()

    with SessionLocal() as db:
        period = db.get(EmploymentPeriod, ids["period_id"])
        employee = db.get(Employee, ids["employee_id"])
        assert period.status == "active"
        assert employee.is_active is True


def test_close_employment_period_refuses_open_project_team_appointment(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        project = Project(
            company_id=ids["company_id"],
            code=f"LIF-PROJ-{uuid.uuid4().hex[:8].upper()}",
            name="Employment Lifecycle Project Team Test",
        )
        db.add(project)
        db.flush()
        db.add(
            ProjectTeamAppointment(
                company_id=ids["company_id"],
                project_id=project.id,
                employee_id=ids["employee_id"],
                responsibility="team_clerk",
                start_date=date.today(),
                assigned_by_user_id=ids["user_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "project-team appointment" in exc.value.detail.lower()
        db.rollback()

    with SessionLocal() as db:
        period = db.get(EmploymentPeriod, ids["period_id"])
        employee = db.get(Employee, ids["employee_id"])
        assert period.status == "active"
        assert employee.is_active is True


def test_close_employment_period_refuses_open_accountable_task(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        project = Project(
            company_id=ids["company_id"],
            code=f"LIF-TASK-{uuid.uuid4().hex[:8].upper()}",
            name="Employment Lifecycle Task Test",
        )
        db.add(project)
        db.flush()
        task = OperationalTask(
            company_id=ids["company_id"],
            project_id=project.id,
            task_code=f"LIF-TASK-{uuid.uuid4().hex[:8].upper()}",
            title="Resolve employee accountability before separation",
            category_code="GENERAL",
            responsible_employee_id=ids["employee_id"],
            issuing_authority_user_id=ids["user_id"],
            created_by_user_id=ids["user_id"],
            status="assigned",
        )
        db.add(task)
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "open operational task" in exc.value.detail.lower()
        db.rollback()

    with SessionLocal() as db:
        period = db.get(EmploymentPeriod, ids["period_id"])
        employee = db.get(Employee, ids["employee_id"])
        assert period.status == "active"
        assert employee.is_active is True


def test_close_employment_period_refuses_unresolved_assigned_hazard(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        db.add(
            SafetyHazard(
                company_id=ids["company_id"],
                hazard_code=f"LIF-HAZ-{uuid.uuid4().hex[:10].upper()}",
                reported_at=datetime.now(timezone.utc) - timedelta(hours=2),
                reported_by_employee_id=ids["employee_id"],
                assigned_to_employee_id=ids["employee_id"],
                category="Equipment",
                severity="high",
                description="A hazard awaiting corrective action.",
                created_by_user_id=ids["user_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "unresolved safety hazard" in exc.value.detail.lower()
        db.rollback()

    with SessionLocal() as db:
        period = db.get(EmploymentPeriod, ids["period_id"])
        employee = db.get(Employee, ids["employee_id"])
        assert period.status == "active"
        assert employee.is_active is True


def test_close_employment_period_refuses_unresolved_assigned_incident(
    employment_case, employment_api_stubs
):
    ids = employment_case
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add(
            SafetyIncident(
                company_id=ids["company_id"],
                incident_code=f"LIF-INC-{uuid.uuid4().hex[:10].upper()}",
                occurred_at=now - timedelta(hours=3),
                reported_at=now - timedelta(hours=2),
                reported_by_employee_id=ids["employee_id"],
                assigned_to_employee_id=ids["employee_id"],
                category="Equipment",
                severity="high",
                description="An incident requiring investigation.",
                created_by_user_id=ids["user_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "unresolved safety incident" in exc.value.detail.lower()
        db.rollback()


def test_close_employment_period_refuses_open_assigned_corrective_action(
    employment_case, employment_api_stubs
):
    ids = employment_case
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        incident = SafetyIncident(
            company_id=ids["company_id"],
            incident_code=f"LIF-INC-{uuid.uuid4().hex[:10].upper()}",
            occurred_at=now - timedelta(hours=3),
            reported_at=now - timedelta(hours=2),
            reported_by_employee_id=ids["employee_id"],
            category="Equipment",
            severity="high",
            description="An incident with a separate corrective action.",
            created_by_user_id=ids["user_id"],
        )
        db.add(incident)
        db.flush()
        db.add(
            SafetyIncidentAction(
                company_id=ids["company_id"],
                incident_id=incident.id,
                title="Complete the corrective work",
                description="Resolve the assigned corrective action.",
                assigned_to_employee_id=ids["employee_id"],
                due_at=now + timedelta(days=3),
                status="open",
                created_by_user_id=ids["user_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "open safety corrective action" in exc.value.detail.lower()
        db.rollback()


def test_close_employment_period_refuses_pending_draft_plan_responsibility(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        project = Project(
            company_id=ids["company_id"],
            code=f"LIF-DRAFT-{uuid.uuid4().hex[:8].upper()}",
            name="Employment Lifecycle Draft Plan Test",
        )
        db.add(project)
        db.flush()
        plan = OperationalPlan(
            company_id=ids["company_id"],
            project_id=project.id,
            code=f"LIF-DRAFT-{uuid.uuid4().hex[:8].upper()}",
            created_by_user_id=ids["user_id"],
        )
        db.add(plan)
        db.flush()
        revision = OperationalPlanRevision(
            company_id=ids["company_id"],
            project_id=project.id,
            plan_id=plan.id,
            revision_number=1,
            title="Draft test plan",
            revision_reason="Pending plan employment lifecycle regression",
            created_by_user_id=ids["user_id"],
            status="draft",
        )
        db.add(revision)
        db.flush()
        db.add(
            OperationalWorkStage(
                company_id=ids["company_id"],
                project_id=project.id,
                plan_revision_id=revision.id,
                stage_code=f"LIF-DRAFT-{uuid.uuid4().hex[:6].upper()}",
                name="Pending assigned operational stage",
                sequence_no=1,
                responsible_employee_id=ids["employee_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "current operational plan revision" in exc.value.detail.lower()
        db.rollback()


def test_close_employment_period_refuses_current_approved_plan_responsibility(
    employment_case, employment_api_stubs
):
    ids = employment_case
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        project = Project(
            company_id=ids["company_id"],
            code=f"LIF-PLAN-{uuid.uuid4().hex[:8].upper()}",
            name="Employment Lifecycle Plan Test",
        )
        db.add(project)
        db.flush()
        plan = OperationalPlan(
            company_id=ids["company_id"],
            project_id=project.id,
            code=f"LIF-PLAN-{uuid.uuid4().hex[:8].upper()}",
            created_by_user_id=ids["user_id"],
        )
        db.add(plan)
        db.flush()
        revision = OperationalPlanRevision(
            company_id=ids["company_id"],
            project_id=project.id,
            plan_id=plan.id,
            revision_number=1,
            title="Approved test plan",
            revision_reason="Employment lifecycle regression",
            created_by_user_id=ids["user_id"],
            submitted_by_user_id=ids["user_id"],
            submitted_at=now - timedelta(days=2),
            status="approved",
            decision_by_user_id=ids["user_id"],
            decision_at=now - timedelta(days=1),
            decision_reason="Approved for test",
        )
        db.add(revision)
        db.flush()
        db.add(
            OperationalWorkStage(
                company_id=ids["company_id"],
                project_id=project.id,
                plan_revision_id=revision.id,
                stage_code=f"LIF-STAGE-{uuid.uuid4().hex[:6].upper()}",
                name="Assigned operational stage",
                sequence_no=1,
                responsible_employee_id=ids["employee_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "current operational plan revision" in exc.value.detail.lower()
        db.rollback()


def test_close_employment_period_refuses_active_training_programme_responsibility(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        db.add(
            TrainingProgram(
                company_id=ids["company_id"],
                programme_code=f"LIF-TRAIN-{uuid.uuid4().hex[:8].upper()}",
                programme_name="Employment Lifecycle Training Test",
                description="",
                category_code="GENERAL",
                provider_type="internal",
                status="planned",
                responsible_employee_id=ids["employee_id"],
                created_by_user_id=ids["user_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "active training programme" in exc.value.detail.lower()
        db.rollback()


def test_close_employment_period_refuses_issued_tool_in_employee_custody(
    employment_case, employment_api_stubs
):
    ids = employment_case
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        item = InventoryItem(
            company_id=ids["company_id"],
            item_code=f"LIF-TOOL-{uuid.uuid4().hex[:8].upper()}",
            name="Tracked lifecycle test tool",
            category="Tools",
            stock_method="individual_asset",
            base_unit="each",
            created_by_user_id=ids["user_id"],
        )
        db.add(item)
        db.flush()
        db.execute(text(
            "ALTER TABLE inventory_tool_assets DISABLE TRIGGER USER"
        ))
        try:
            db.add(
                InventoryToolAsset(
                    company_id=ids["company_id"],
                    item_id=item.id,
                    asset_tag=f"LIF-ASSET-{uuid.uuid4().hex[:8].upper()}",
                    stock_condition="available",
                    status="issued",
                    current_custodian_employee_id=ids["employee_id"],
                    registered_at=now,
                    registered_by_user_id=ids["user_id"],
                )
            )
            db.flush()
        finally:
            db.execute(text(
                "ALTER TABLE inventory_tool_assets ENABLE TRIGGER USER"
            ))
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "recorded custodian" in exc.value.detail.lower()
        db.rollback()


def test_close_employment_period_suspends_active_operational_authorisations(
    employment_case, employment_api_stubs
):
    ids = employment_case
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        definition = AuthorisationDefinition(
            company_id=ids["company_id"],
            code=f"LIF-AUTH-{uuid.uuid4().hex[:8].upper()}",
            name="Lifecycle Test Equipment Authorisation",
            scope_type="activity",
            description="Employment closure regression",
        )
        db.add(definition)
        db.flush()
        authorisation = EmployeeOperationalAuthorisation(
            company_id=ids["company_id"],
            employee_id=ids["employee_id"],
            authorisation_definition_id=definition.id,
            scope_type="activity",
            scope_code="LIFECYCLE_TEST",
            authorisation_level="operator",
            effective_start_date=date(2020, 1, 1),
            grant_reason="Regression test grant",
            granted_at=now - timedelta(days=30),
            granted_by_user_id=ids["user_id"],
            status="active",
        )
        db.add(authorisation)
        db.commit()
        authorisation_id = authorisation.id

        employment_api.close_employment_period(
            ids["employee_id"],
            EmploymentStatusClose(
                status="resigned",
                effective_date=date.today(),
                reason="Resignation",
            ),
            _request(),
            db,
            _auth(ids["user_id"]),
        )

        db.refresh(authorisation)
        assert authorisation.status == "suspended"
        events = db.scalars(
            select(EmployeeAuthorisationEvent).where(
                EmployeeAuthorisationEvent.company_id == ids["company_id"],
                EmployeeAuthorisationEvent.authorisation_id == authorisation_id,
            )
        ).all()
        assert len(events) == 1
        assert events[0].event_type == "suspended"
        assert events[0].effective_date == date.today()
        assert "employment ended" in events[0].reason.lower()


def test_close_employment_period_refuses_unresolved_assigned_machinery_defect(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        db.add(
            MachineryDefect(
                company_id=ids["company_id"],
                machinery_asset_id=ids["machinery_asset_id"],
                reported_by_employee_id=ids["employee_id"],
                assigned_to_employee_id=ids["employee_id"],
                reported_at=datetime.now(timezone.utc) - timedelta(hours=2),
                category="mechanical",
                severity="high",
                safety_related=True,
                operation_restricted=True,
                description="A defect awaiting corrective work.",
                created_by_user_id=ids["user_id"],
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="resigned",
                    effective_date=date.today(),
                    reason="Resignation",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        assert "unresolved machinery defect" in exc.value.detail.lower()
        db.rollback()


def test_close_employment_period_requires_dedicated_permission(
    employment_case, monkeypatch
):
    ids = employment_case

    def deny_employment_management(db, auth, company_id, permission):
        if permission == "employment.manage":
            raise HTTPException(status_code=403, detail="Forbidden")

    monkeypatch.setattr(
        employment_api, "require_company_permission", deny_employment_management
    )

    with SessionLocal() as db:
        with pytest.raises(HTTPException) as exc:
            employment_api.close_employment_period(
                ids["employee_id"],
                EmploymentStatusClose(
                    status="deceased",
                    effective_date=date.today(),
                    reason="Test",
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 403
        db.rollback()

    with SessionLocal() as db:
        period = db.get(EmploymentPeriod, ids["period_id"])
        employee = db.get(Employee, ids["employee_id"])
        assert period.status == "active"
        assert employee.is_active is True



def test_generic_deactivation_cannot_bypass_active_employment(
    employment_case, monkeypatch
):
    ids = employment_case
    monkeypatch.setattr(
        employees_api, "require_company_permission", lambda *a, **k: None
    )

    with SessionLocal() as db:
        with pytest.raises(HTTPException) as exc:
            employees_api.deactivate_employee(
                ids["employee_id"], _request(), db, _auth(ids["user_id"])
            )
        assert exc.value.status_code == 409
        db.rollback()

    with SessionLocal() as db:
        employee = db.get(Employee, ids["employee_id"])
        assert employee.is_active is True


def test_generic_reactivation_cannot_bypass_rehire_workflow(
    employment_case, employment_api_stubs, monkeypatch
):
    ids = employment_case
    with SessionLocal() as db:
        employment_api.close_employment_period(
            ids["employee_id"],
            EmploymentStatusClose(
                status="resigned",
                effective_date=date.today(),
                reason="Resigned",
            ),
            _request(),
            db,
            _auth(ids["user_id"]),
        )

    monkeypatch.setattr(
        employees_api, "require_company_permission", lambda *a, **k: None
    )
    with SessionLocal() as db:
        with pytest.raises(HTTPException) as exc:
            employees_api.reactivate_employee(
                ids["employee_id"], _request(), db, _auth(ids["user_id"])
            )
        assert exc.value.status_code == 409
        db.rollback()

    with SessionLocal() as db:
        employee = db.get(Employee, ids["employee_id"])
        period = db.get(EmploymentPeriod, ids["period_id"])
        assert employee.is_active is False
        assert period.status == "resigned"



def test_resigned_employee_can_be_rehired_into_a_new_period_and_assignment(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        employment_api.close_employment_period(
            ids["employee_id"],
            EmploymentStatusClose(
                status="resigned",
                effective_date=date.today(),
                reason="Resigned in good standing",
            ),
            _request(),
            db,
            _auth(ids["user_id"]),
        )

    with SessionLocal() as db:
        site = db.scalar(select(Site).where(Site.company_id == ids["company_id"]))
        position = db.scalar(
            select(Position).where(Position.company_id == ids["company_id"])
        )
        start_date = date.today() + timedelta(days=1)
        result = employment_api.rehire_employee(
            ids["employee_id"],
            employment_api.EmploymentRehireCreate(
                site_id=site.id,
                position_id=position.id,
                start_date=start_date,
                notes="Rehired into a new role.",
            ),
            _request(),
            db,
            _auth(ids["user_id"]),
        )

        assert result["employee"].is_active is True
        assert result["employment_period"].status == "active"
        assert result["employment_period"].start_date == start_date
        assert employee_is_employed_on(
            db, result["employee"], date.today()
        ) is False
        assert employee_is_employed_on(
            db, result["employee"], start_date
        ) is True
        assert result["event"].event_type == "rehired"
        assert result["event"].from_status is None
        assert result["event"].to_status == "active"
        assert result["event"].reason is None
        assert result["event"].effective_date == start_date

        periods = db.scalars(
            select(EmploymentPeriod)
            .where(EmploymentPeriod.employee_id == ids["employee_id"])
            .order_by(EmploymentPeriod.start_date)
        ).all()
        assignments = db.scalars(
            select(EmploymentAssignment)
            .where(EmploymentAssignment.employee_id == ids["employee_id"])
            .order_by(EmploymentAssignment.start_date)
        ).all()
        assert len(periods) == 2
        assert len(assignments) == 2
        assert assignments[1].start_date == start_date


@pytest.mark.parametrize("terminal_status", ["dismissed", "deceased"])
def test_dismissed_or_deceased_employee_cannot_be_rehired(
    employment_case, employment_api_stubs, terminal_status
):
    ids = employment_case
    with SessionLocal() as db:
        employment_api.close_employment_period(
            ids["employee_id"],
            EmploymentStatusClose(
                status=terminal_status,
                effective_date=date.today(),
                reason="Terminal employment status",
            ),
            _request(),
            db,
            _auth(ids["user_id"]),
        )

    with SessionLocal() as db:
        site = db.scalar(select(Site).where(Site.company_id == ids["company_id"]))
        position = db.scalar(
            select(Position).where(Position.company_id == ids["company_id"])
        )
        with pytest.raises(HTTPException) as exc:
            employment_api.rehire_employee(
                ids["employee_id"],
                employment_api.EmploymentRehireCreate(
                    site_id=site.id,
                    position_id=position.id,
                    start_date=date.today() + timedelta(days=1),
                ),
                _request(),
                db,
                _auth(ids["user_id"]),
            )
        assert exc.value.status_code == 409
        db.rollback()

    with SessionLocal() as db:
        employee = db.get(Employee, ids["employee_id"])
        periods = db.scalars(
            select(EmploymentPeriod).where(
                EmploymentPeriod.employee_id == ids["employee_id"]
            )
        ).all()
        assert employee.is_active is False
        assert len(periods) == 1
        assert periods[0].status == terminal_status



def test_employment_history_returns_periods_and_reason_free_events(
    employment_case, employment_api_stubs
):
    ids = employment_case
    with SessionLocal() as db:
        db.add(EmploymentStatusEvent(
            company_id=ids["company_id"],
            employee_id=ids["employee_id"],
            employment_period_id=ids["period_id"],
            event_type="commenced",
            from_status=None,
            to_status="active",
            effective_date=date(2020, 1, 1),
            actor_user_id=ids["user_id"],
            reason=None,
        ))
        db.commit()

    with SessionLocal() as db:
        result = employment_api.list_employment_history(
            ids["employee_id"], 100, 0, db, _auth(ids["user_id"])
        )

    assert result["employee_id"] == ids["employee_id"]
    assert len(result["periods"]) == 1
    assert result["periods"][0].status == "active"
    assert len(result["events"]) == 1
    event_data = EmploymentStatusEventHistoryRead.model_validate(
        result["events"][0]
    ).model_dump()
    assert event_data["event_type"] == "commenced"
    assert "reason" not in event_data
    assert "actor_user_id" not in event_data


def test_employment_history_requires_dedicated_read_permission(
    employment_case, monkeypatch
):
    ids = employment_case

    def deny_history_read(db, auth, company_id, permission):
        assert permission == "employment.history.read"
        raise HTTPException(status_code=403, detail="Forbidden")

    monkeypatch.setattr(
        employment_api, "require_company_permission", deny_history_read
    )
    with SessionLocal() as db:
        with pytest.raises(HTTPException) as exc:
            employment_api.list_employment_history(
                ids["employee_id"], 100, 0, db, _auth(ids["user_id"])
            )
        assert exc.value.status_code == 403


def test_employment_eligibility_uses_inclusive_period_dates(employment_case):
    ids = employment_case
    with SessionLocal() as db:
        employee = db.get(Employee, ids["employee_id"])
        assert employee_is_employed_on(db, employee, date(2019, 12, 31)) is False
        assert employee_is_employed_on(db, employee, date(2020, 1, 1)) is True
        assert employee_is_employed_for_interval(
            db, employee, date(2020, 1, 1), date(2020, 1, 2)
        ) is True

        period = db.get(EmploymentPeriod, ids["period_id"])
        period.end_date = date(2026, 12, 31)
        period.status = "resigned"
        period.status_changed_at = datetime.now(timezone.utc)
        period.status_changed_by_user_id = ids["user_id"]
        period.status_reason = "Test-only historical closure"
        employee.is_active = False
        db.flush()

        assert employee_is_employed_on(db, employee, date(2026, 12, 31)) is True
        assert employee_is_employed_on(db, employee, date(2027, 1, 1)) is False
        assert employee_is_employed_for_interval(
            db, employee, date(2026, 12, 30), date(2026, 12, 31)
        ) is True
        assert employee_is_employed_for_interval(
            db, employee, date(2026, 12, 30), date(2027, 1, 1)
        ) is False
        db.rollback()


def test_unperioded_legacy_employee_fallback_does_not_infer_future_employment(
    employment_case,
):
    ids = employment_case
    with SessionLocal() as db:
        legacy_employee = Employee(
            company_id=ids["company_id"],
            employee_number=f"LEG-{uuid.uuid4().hex[:10].upper()}",
            first_name="Legacy",
            last_name="Employee",
            is_active=True,
            employment_legacy_compatibility=True,
        )
        db.add(legacy_employee)
        db.flush()

        assert employee_is_employed_on(db, legacy_employee, date.today()) is True
        assert employee_is_employed_on(
            db, legacy_employee, date.today() + timedelta(days=1)
        ) is False
        assert employee_is_employed_for_interval(
            db, legacy_employee, date.today(), None
        ) is True
        assert employee_is_employed_for_interval(
            db, legacy_employee, date.today(), date.today() + timedelta(days=30)
        ) is True
        assert employee_is_employed_for_interval(
            db, legacy_employee, date.today() + timedelta(days=1), None
        ) is False
        db.rollback()


def test_unperioded_new_employee_identity_is_not_employment_eligible(
    employment_case,
):
    ids = employment_case
    with SessionLocal() as db:
        employee = Employee(
            company_id=ids["company_id"],
            employee_number=f"NEW-{uuid.uuid4().hex[:10].upper()}",
            first_name="New",
            last_name="Identity",
            is_active=True,
            employment_legacy_compatibility=False,
        )
        db.add(employee)
        db.flush()

        assert employee_is_employed_on(db, employee, date.today()) is False
        assert employee_is_employed_for_interval(
            db, employee, date.today(), None
        ) is False
        db.rollback()
