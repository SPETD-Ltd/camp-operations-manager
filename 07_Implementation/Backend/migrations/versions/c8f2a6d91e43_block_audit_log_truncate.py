"""Prevent truncation of immutable audit logs.

Revision ID: c8f2a6d91e43
Revises: a7c4e91b2d60
"""

from typing import Sequence, Union

from alembic import op


revision: str = "c8f2a6d91e43"
down_revision: Union[str, Sequence[str], None] = "a7c4e91b2d60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TRIGGER trg_audit_logs_no_truncate
        BEFORE TRUNCATE ON audit_logs
        FOR EACH STATEMENT
        EXECUTE FUNCTION prevent_audit_log_mutation()
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS trg_audit_logs_no_truncate
        ON audit_logs
    """)
