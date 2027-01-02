"""Block TRUNCATE on existing append-only event histories.

Revision ID: f2b8d4a6c910
Revises: f1a7c9d3e620
"""

from typing import Sequence, Union

from alembic import op


revision: str = "f2b8d4a6c910"
down_revision: Union[str, Sequence[str], None] = "f1a7c9d3e620"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TRUNCATE_GUARD_TABLES = (
    "sync_outbox_events",
    "attendance_review_events",
    "overtime_review_events",
    "document_scan_attempts",
)


def upgrade() -> None:
    # These tables already reject row-level UPDATE/DELETE. TRUNCATE bypasses
    # those triggers, so add statement-level guards using the same append-only
    # rejection function as the other protected operational histories.
    for table in TRUNCATE_GUARD_TABLES:
        op.execute(
            f"CREATE TRIGGER trg_{table}_no_truncate "
            f"BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT "
            "EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
        )


def downgrade() -> None:
    for table in TRUNCATE_GUARD_TABLES:
        op.execute(
            f"DROP TRIGGER IF EXISTS trg_{table}_no_truncate ON {table}"
        )
