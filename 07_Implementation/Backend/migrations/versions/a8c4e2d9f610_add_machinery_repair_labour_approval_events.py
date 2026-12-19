"""Add independent review history for machinery repair labour.

Revision ID: a8c4e2d9f610
Revises: f4c8a2d6e190
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "a8c4e2d9f610"
down_revision: Union[str, Sequence[str], None] = "f4c8a2d6e190"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_machinery_repair_labour_id_company",
        "machinery_repair_labour_entries",
        ["id", "company_id"],
    )
    op.create_table(
        "machinery_repair_labour_approval_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("labour_entry_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("repair_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("approved_by_employee_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recorded_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("outcome", sa.String(length=20), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_machinery_repair_labour_approval_company"),
        sa.ForeignKeyConstraint(
            ["labour_entry_id", "company_id"],
            ["machinery_repair_labour_entries.id", "machinery_repair_labour_entries.company_id"],
            name="fk_machinery_repair_labour_approval_entry_company",
        ),
        sa.ForeignKeyConstraint(
            ["repair_id", "company_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id"],
            name="fk_machinery_repair_labour_approval_repair_company",
        ),
        sa.ForeignKeyConstraint(
            ["approved_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_labour_approval_employee_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_labour_approval_actor_membership",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_machinery_repair_labour_approval_events"),
        sa.CheckConstraint(
            "outcome IN ('approved', 'rejected')",
            name="ck_machinery_repair_labour_approval_outcome",
        ),
        sa.CheckConstraint(
            "length(trim(notes)) > 0",
            name="ck_machinery_repair_labour_approval_notes",
        ),
    )
    op.create_index(
        "ix_machinery_repair_labour_approval_time",
        "machinery_repair_labour_approval_events",
        ["company_id", "labour_entry_id", "decided_at"],
    )
    op.execute("""
        CREATE FUNCTION prevent_machinery_repair_labour_approval_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Machinery repair labour approval events are append-only'
                USING ERRCODE = '55000';
        END;
        $$;
    """)
    op.execute("""
        CREATE TRIGGER trg_machinery_repair_labour_approval_append_only
        BEFORE UPDATE OR DELETE ON machinery_repair_labour_approval_events
        FOR EACH ROW EXECUTE FUNCTION prevent_machinery_repair_labour_approval_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_machinery_repair_labour_approval_append_only "
        "ON machinery_repair_labour_approval_events"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_repair_labour_approval_mutation()")
    op.drop_index(
        "ix_machinery_repair_labour_approval_time",
        table_name="machinery_repair_labour_approval_events",
    )
    op.drop_table("machinery_repair_labour_approval_events")
    op.drop_constraint(
        "uq_machinery_repair_labour_id_company",
        "machinery_repair_labour_entries",
        type_="unique",
    )
