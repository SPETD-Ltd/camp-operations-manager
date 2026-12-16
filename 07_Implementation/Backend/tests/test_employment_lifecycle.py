import uuid
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.database import SessionLocal
from app.models import (
    Company,
    CompanyMembership,
    Employee,
    EmploymentPeriod,
    EmploymentStatusEvent,
    User,
)


@pytest.fixture
def employment_identity():
    suffix = uuid.uuid4().hex
    company = Company(code=f"EMP-{suffix[:12]}", name="Employment Lifecycle Test")
    user = User(
        username=f"employment_test_{suffix[:12]}",
        password_hash="test-only-password-hash",
    )
    with SessionLocal() as db:
        db.add_all([company, user])
        db.flush()
        membership = CompanyMembership(user_id=user.id, company_id=company.id)
        employee = Employee(
            company_id=company.id,
            employee_number=f"EMP-{suffix[:12]}",
            first_name="Test",
            last_name="Employee",
        )
        db.add_all([membership, employee])
        db.commit()
        ids = (company.id, user.id, employee.id)
    yield ids
    company_id, user_id, employee_id = ids
    with SessionLocal() as db:
        db.rollback()
        db.execute(text("ALTER TABLE employment_status_events DISABLE TRIGGER USER"))
        db.execute(delete(EmploymentStatusEvent).where(EmploymentStatusEvent.company_id == company_id))
        db.execute(text("ALTER TABLE employment_status_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE employment_periods DISABLE TRIGGER USER"))
        db.execute(delete(EmploymentPeriod).where(EmploymentPeriod.company_id == company_id))
        db.execute(text("ALTER TABLE employment_periods ENABLE TRIGGER USER"))
        db.execute(delete(Employee).where(Employee.id == employee_id))
        db.execute(delete(CompanyMembership).where(CompanyMembership.company_id == company_id))
        db.execute(delete(User).where(User.id == user_id))
        db.execute(delete(Company).where(Company.id == company_id))
        db.commit()


def _period(company_id, employee_id, *, start, end=None, status="active", actor_id=None, reason=None):
    ended = status != "active"
    return EmploymentPeriod(
        company_id=company_id,
        employee_id=employee_id,
        start_date=start,
        end_date=end,
        status=status,
        status_changed_at=datetime.now(timezone.utc) if ended else None,
        status_changed_by_user_id=actor_id if ended else None,
        status_reason=reason if ended else None,
    )


def test_employment_period_rejects_overlapping_periods(employment_identity):
    company_id, user_id, employee_id = employment_identity
    with SessionLocal() as db:
        db.add(_period(company_id, employee_id, start=date(2026, 1, 1), end=date(2026, 1, 10),
                       status="resigned", actor_id=user_id, reason="Resigned"))
        db.commit()
        db.add(_period(company_id, employee_id, start=date(2026, 1, 10)))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_employment_period_rejects_rehire_after_dismissal(employment_identity):
    company_id, user_id, employee_id = employment_identity
    with SessionLocal() as db:
        db.add(_period(company_id, employee_id, start=date(2026, 1, 1), end=date(2026, 1, 10),
                       status="dismissed", actor_id=user_id, reason="Dismissed"))
        db.commit()
        db.add(_period(company_id, employee_id, start=date(2026, 2, 1)))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_employment_period_allows_non_overlapping_rehire_after_resignation(employment_identity):
    company_id, user_id, employee_id = employment_identity
    with SessionLocal() as db:
        db.add(_period(company_id, employee_id, start=date(2026, 1, 1), end=date(2026, 1, 10),
                       status="resigned", actor_id=user_id, reason="Resigned"))
        db.commit()
        db.add(_period(company_id, employee_id, start=date(2026, 2, 1)))
        db.commit()
        assert db.query(EmploymentPeriod).filter_by(employee_id=employee_id).count() == 2


def test_employment_status_events_are_append_only(employment_identity):
    company_id, user_id, employee_id = employment_identity
    with SessionLocal() as db:
        period = _period(company_id, employee_id, start=date(2026, 1, 1))
        db.add(period)
        db.flush()
        event = EmploymentStatusEvent(
            company_id=company_id,
            employee_id=employee_id,
            employment_period_id=period.id,
            event_type="commenced",
            from_status=None,
            to_status="active",
            effective_date=date(2026, 1, 1),
            actor_user_id=user_id,
        )
        db.add(event)
        db.commit()
        event_id = event.id
        db.execute(
            text("UPDATE employment_status_events SET reason = 'tampered' WHERE id = :id"),
            {"id": event_id},
        )
        with pytest.raises(DBAPIError):
            db.commit()
        db.rollback()


def test_employment_period_rejects_rehire_after_death(employment_identity):
    company_id, user_id, employee_id = employment_identity
    with SessionLocal() as db:
        db.add(_period(company_id, employee_id, start=date(2026, 1, 1), end=date(2026, 1, 10),
                       status="deceased", actor_id=user_id, reason="Employee deceased"))
        db.commit()
        db.add(_period(company_id, employee_id, start=date(2026, 2, 1)))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_closed_employment_period_cannot_be_rewritten(employment_identity):
    company_id, user_id, employee_id = employment_identity
    with SessionLocal() as db:
        period = _period(company_id, employee_id, start=date(2026, 1, 1), end=date(2026, 1, 10),
                         status="resigned", actor_id=user_id, reason="Resigned")
        db.add(period)
        db.commit()
        period.status = "dismissed"
        period.status_reason = "Rewrite"
        with pytest.raises(DBAPIError):
            db.commit()
        db.rollback()


def test_employment_period_cannot_be_deleted(employment_identity):
    company_id, user_id, employee_id = employment_identity
    with SessionLocal() as db:
        period = _period(company_id, employee_id, start=date(2026, 1, 1), end=date(2026, 1, 10),
                         status="resigned", actor_id=user_id, reason="Resigned")
        db.add(period)
        db.commit()
        db.delete(period)
        with pytest.raises(DBAPIError):
            db.commit()
        db.rollback()
