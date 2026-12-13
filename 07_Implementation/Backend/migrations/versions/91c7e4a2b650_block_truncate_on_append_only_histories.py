"""Block TRUNCATE on append-only operational and security histories.

Revision ID: 91c7e4a2b650
Revises: f8a4c1d7e203
Create Date: 2026-12-13
"""

from typing import Sequence, Union

from alembic import op


revision: str = "91c7e4a2b650"
down_revision: Union[str, Sequence[str], None] = "a61d9f3c7b20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Row-level UPDATE/DELETE triggers do not fire for TRUNCATE. These
    # statement-level guards complete the append-only protection.
    for table in (
        "sync_outbox_events",
        "attendance_review_events",
        "overtime_review_events",
    ):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_no_truncate
            BEFORE TRUNCATE ON {table}
            FOR EACH STATEMENT
            EXECUTE FUNCTION campops_reject_append_only_event_mutation()
            """
        )

    op.execute("""
        CREATE TRIGGER trg_document_scan_attempts_no_truncate
        BEFORE TRUNCATE ON document_scan_attempts
        FOR EACH STATEMENT
        EXECUTE FUNCTION prevent_document_scan_attempt_mutation()
    """)


def downgrade() -> None:
    for table in (
        "sync_outbox_events",
        "attendance_review_events",
        "overtime_review_events",
    ):
        op.execute(
            f"DROP TRIGGER IF EXISTS trg_{table}_no_truncate ON {table}"
        )

    op.execute("""
        DROP TRIGGER IF EXISTS trg_document_scan_attempts_no_truncate
        ON document_scan_attempts
    """)
