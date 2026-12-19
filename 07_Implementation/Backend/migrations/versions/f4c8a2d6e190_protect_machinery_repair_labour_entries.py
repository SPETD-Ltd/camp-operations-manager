"""Protect machinery repair labour records from mutation.

Revision ID: f4c8a2d6e190
Revises: e6b2c9a4d710
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op


revision: str = "f4c8a2d6e190"
down_revision: Union[str, Sequence[str], None] = "e6b2c9a4d710"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION prevent_machinery_repair_labour_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Machinery repair labour entries are append-only'
                USING ERRCODE = '55000';
        END;
        $$;
    """)
    op.execute("""
        CREATE TRIGGER trg_machinery_repair_labour_entries_append_only
        BEFORE UPDATE OR DELETE ON machinery_repair_labour_entries
        FOR EACH ROW EXECUTE FUNCTION prevent_machinery_repair_labour_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_machinery_repair_labour_entries_append_only "
        "ON machinery_repair_labour_entries"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_repair_labour_mutation()")
