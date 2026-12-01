"""Protect sync and review histories as append-only records.

Revision ID: d7c3a91e5b42
Revises: a4e5ad53a3ae
Create Date: 2026-12-01
"""
from typing import Sequence, Union

from alembic import op


revision: str = "d7c3a91e5b42"
down_revision: Union[str, Sequence[str], None] = "a4e5ad53a3ae"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


TABLES = (
    "sync_outbox_events",
    "attendance_review_events",
    "overtime_review_events",
)


def upgrade() -> None:
    op.execute(r"""
    CREATE OR REPLACE FUNCTION campops_reject_append_only_event_mutation()
    RETURNS trigger AS $$
    BEGIN
        RAISE EXCEPTION '% is append-only; % is not permitted',
            TG_TABLE_NAME, TG_OP
            USING ERRCODE = '23514';
    END;
    $$ LANGUAGE plpgsql;
    """)
    for table in TABLES:
        op.execute(
            f"CREATE TRIGGER trg_{table}_append_only "
            f"BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION campops_reject_append_only_event_mutation()"
        )


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_append_only ON {table}")
    op.execute("DROP FUNCTION IF EXISTS campops_reject_append_only_event_mutation()")
