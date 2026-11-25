import uuid

from sqlalchemy import text

from app.database import SessionLocal
from app.models.audit import AuditLog
from app.services.audit import record_audit_event


def test_audit_event_is_recorded_and_sensitive_values_are_redacted():
    with SessionLocal() as db:
        event = record_audit_event(
            db,
            actor_user_id=uuid.uuid4(),
            company_id=uuid.uuid4(),
            action="user.updated",
            entity_type="user",
            entity_id=uuid.uuid4(),
            details={
                "username": "test-user",
                "password": "must-not-appear",
                "password_hash": "must-not-appear",
                "changes": {
                    "email": "new@example.invalid",
                    "access_token": "must-not-appear",
                },
            },
        )
        db.flush()
        db.refresh(event)

        saved = db.get(AuditLog, event.id)

        assert saved is not None
        assert saved.action == "user.updated"
        assert saved.details["username"] == "test-user"
        assert saved.details["password"] == "[REDACTED]"
        assert saved.details["password_hash"] == "[REDACTED]"
        assert saved.details["changes"]["access_token"] == "[REDACTED]"
        assert saved.created_at is not None

        # Keep the test database clean.
        db.rollback()


def test_audit_event_does_not_commit_the_callers_transaction():
    with SessionLocal() as db:
        event = record_audit_event(
            db,
            actor_user_id=None,
            company_id=None,
            action="system.test",
            entity_type="system",
        )

        assert event in db.new
        assert db.in_transaction()

        db.rollback()


def test_audit_log_has_database_immutability_trigger():
    with SessionLocal() as db:
        result = db.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_trigger
                    WHERE tgrelid = 'audit_logs'::regclass
                      AND tgname = 'trg_audit_logs_immutable'
                      AND NOT tgisinternal
                      AND tgenabled = 'O'
                )
            """)
        ).scalar_one()

        assert result is True


def test_audit_redaction_handles_camel_case_and_nested_secrets():
    from app.services.audit import _redact_sensitive_values

    cleaned = _redact_sensitive_values({
        "apiKey": "secret",
        "privateKey": "secret",
        "clientSecret": "secret",
        "refreshToken": "secret",
        "access_token": "secret",
        "ordinary_field": "preserved",
        "nested": [
            {"passwordHash": "secret"},
            {"deviceCredential": "secret"},
        ],
    })

    assert cleaned["apiKey"] == "[REDACTED]"
    assert cleaned["privateKey"] == "[REDACTED]"
    assert cleaned["clientSecret"] == "[REDACTED]"
    assert cleaned["refreshToken"] == "[REDACTED]"
    assert cleaned["access_token"] == "[REDACTED]"
    assert cleaned["ordinary_field"] == "preserved"
    assert cleaned["nested"][0]["passwordHash"] == "[REDACTED]"
    assert cleaned["nested"][1]["deviceCredential"] == "[REDACTED]"
