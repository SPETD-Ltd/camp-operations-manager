import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.database import SessionLocal


APPEND_ONLY_TABLES = (
    ("sync_outbox_events", "append-only"),
    ("attendance_review_events", "append-only"),
    ("overtime_review_events", "append-only"),
    ("document_scan_attempts", "append-only"),
)

ROW_MUTATION_TRIGGER_NAMES = (
    ("sync_outbox_events", "trg_sync_outbox_events_append_only"),
    ("attendance_review_events", "trg_attendance_review_events_append_only"),
    ("overtime_review_events", "trg_overtime_review_events_append_only"),
    ("document_scan_attempts", "trg_document_scan_attempt_immutable"),
)


@pytest.mark.parametrize(
    ("table_name", "trigger_name"),
    ROW_MUTATION_TRIGGER_NAMES,
)
def test_append_only_history_has_enabled_row_mutation_trigger(table_name, trigger_name):
    with SessionLocal() as db:
        enabled = db.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_trigger
                    WHERE tgrelid = to_regclass(:table_name)
                      AND tgname = :trigger_name
                      AND NOT tgisinternal
                      AND tgenabled = 'O'
                )
            """),
            {
                "table_name": f"public.{table_name}",
                "trigger_name": trigger_name,
            },
        ).scalar_one()

        assert enabled is True



@pytest.mark.parametrize(
    ("table_name", "expected_error_text"),
    APPEND_ONLY_TABLES,
)
def test_append_only_history_rejects_truncate(table_name, expected_error_text):
    # Table names come only from the fixed allow-list above.
    with SessionLocal() as db:
        with pytest.raises(DBAPIError) as exc_info:
            db.execute(text(f"TRUNCATE TABLE public.{table_name} CASCADE"))

        assert expected_error_text in str(exc_info.value.orig).lower()
        db.rollback()


@pytest.mark.parametrize(
    "table_name",
    [table_name for table_name, _ in APPEND_ONLY_TABLES],
)
def test_append_only_history_has_enabled_truncate_trigger(table_name):
    with SessionLocal() as db:
        enabled = db.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_trigger
                    WHERE tgrelid = to_regclass(:table_name)
                      AND tgname = :trigger_name
                      AND NOT tgisinternal
                      AND tgenabled = 'O'
                )
            """),
            {
                "table_name": f"public.{table_name}",
                "trigger_name": f"trg_{table_name}_no_truncate",
            },
        ).scalar_one()

        assert enabled is True
