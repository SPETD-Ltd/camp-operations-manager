import uuid
from datetime import date
from types import SimpleNamespace

from starlette.requests import Request
from sqlalchemy import delete, select, text

from app.database import SessionLocal
from app.models import (
    Company,
    CompanyMembership,
    Employee,
    EmploymentAssignment,
    EmploymentPeriod,
    EmploymentStatusEvent,
    Position,
    Site,
    User,
)
from app.schemas.onboarding import EmployeeOnboardCreate
from app.api import employees as employee_api


def test_onboarding_creates_initial_employment_period_and_event(monkeypatch):
    suffix = uuid.uuid4().hex[:12]
    company = Company(code=f"ONB-{suffix}", name="Onboarding Integration Test")
    user = User(
        username=f"onboarding_{suffix}",
        password_hash="test-only-password-hash",
    )
    with SessionLocal() as db:
        db.add_all([company, user])
        db.flush()
        membership = CompanyMembership(
            user_id=user.id,
            company_id=company.id,
        )
        site = Site(
            company_id=company.id,
            code=f"S-{suffix}",
            name="Test Site",
        )
        position = Position(
            company_id=company.id,
            code=f"P-{suffix}",
            name="Test Position",
        )
        db.add_all([membership, site, position])
        db.commit()

        company_id = company.id
        user_id = user.id
        site_id = site.id
        position_id = position.id

    monkeypatch.setattr(
        employee_api,
        "require_company_permission",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        employee_api,
        "record_employee_sync_event",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        employee_api,
        "record_employment_period_sync_event",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        employee_api,
        "record_employment_status_event_sync_event",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        employee_api,
        "record_audit_event",
        lambda *args, **kwargs: None,
    )

    request = Request({
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/v1/employees/onboard",
        "raw_path": b"/api/v1/employees/onboard",
        "query_string": b"",
        "headers": [],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    })
    auth = SimpleNamespace(user=SimpleNamespace(id=user_id))
    payload = EmployeeOnboardCreate(
        company_id=company_id,
        employee_number=f"EMP-{suffix}",
        first_name="Test",
        last_name="Hire",
        site_id=site_id,
        position_id=position_id,
        start_date=date(2026, 12, 17),
    )

    employee_id = None
    try:
        with SessionLocal() as db:
            result = employee_api.onboard_employee(
                payload,
                request,
                db,
                auth,
            )
            employee_id = result["employee"].id
            assert result["assignment"].employee_id == employee_id

            period = db.scalar(
                select(EmploymentPeriod).where(
                    EmploymentPeriod.company_id == company_id,
                    EmploymentPeriod.employee_id == employee_id,
                )
            )
            assert period is not None
            assert period.start_date == payload.start_date
            assert period.status == "active"
            assert period.end_date is None

            event = db.scalar(
                select(EmploymentStatusEvent).where(
                    EmploymentStatusEvent.company_id == company_id,
                    EmploymentStatusEvent.employee_id == employee_id,
                )
            )
            assert event is not None
            assert event.employment_period_id == period.id
            assert event.event_type == "commenced"
            assert event.from_status is None
            assert event.to_status == "active"
            assert event.effective_date == payload.start_date
            assert event.actor_user_id == user_id
    finally:
        with SessionLocal() as db:
            db.execute(text(
                "ALTER TABLE employment_status_events DISABLE TRIGGER USER"
            ))
            db.execute(delete(EmploymentStatusEvent).where(
                EmploymentStatusEvent.company_id == company_id
            ))
            db.execute(text(
                "ALTER TABLE employment_status_events ENABLE TRIGGER USER"
            ))
            db.execute(text(
                "ALTER TABLE employment_periods DISABLE TRIGGER USER"
            ))
            db.execute(delete(EmploymentPeriod).where(
                EmploymentPeriod.company_id == company_id
            ))
            db.execute(text(
                "ALTER TABLE employment_periods ENABLE TRIGGER USER"
            ))
            db.execute(delete(EmploymentAssignment).where(
                EmploymentAssignment.company_id == company_id
            ))
            if employee_id is not None:
                db.execute(delete(Employee).where(Employee.id == employee_id))
            db.execute(delete(Position).where(Position.company_id == company_id))
            db.execute(delete(Site).where(Site.company_id == company_id))
            db.execute(delete(CompanyMembership).where(
                CompanyMembership.company_id == company_id
            ))
            db.execute(delete(User).where(User.id == user_id))
            db.execute(delete(Company).where(Company.id == company_id))
            db.commit()
