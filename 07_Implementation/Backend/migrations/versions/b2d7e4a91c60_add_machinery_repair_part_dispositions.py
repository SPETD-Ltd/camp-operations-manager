"""Add attributable repair parts disposition records.

Revision ID: b2d7e4a91c60
Revises: a8c4e2d9f610
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "b2d7e4a91c60"
down_revision: Union[str, Sequence[str], None] = "a8c4e2d9f610"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_repair_part_dispositions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("part_issue_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recorded_by_employee_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recorded_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("installed_quantity", sa.Numeric(16, 3), server_default="0", nullable=False),
        sa.Column("scrapped_quantity", sa.Numeric(16, 3), server_default="0", nullable=False),
        sa.Column("retained_quantity", sa.Numeric(16, 3), server_default="0", nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_machinery_repair_part_disposition_company"),
        sa.ForeignKeyConstraint(
            ["part_issue_id", "company_id"],
            ["machinery_repair_part_issues.id", "machinery_repair_part_issues.company_id"],
            name="fk_machinery_repair_part_disposition_issue_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_part_disposition_employee_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_disposition_actor_membership",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_machinery_repair_part_dispositions"),
        sa.UniqueConstraint("id", "company_id", name="uq_machinery_repair_part_disposition_id_company"),
        sa.UniqueConstraint("part_issue_id", name="uq_machinery_repair_part_disposition_issue"),
        sa.CheckConstraint("installed_quantity >= 0", name="ck_machinery_repair_part_disposition_installed_nonnegative"),
        sa.CheckConstraint("scrapped_quantity >= 0", name="ck_machinery_repair_part_disposition_scrapped_nonnegative"),
        sa.CheckConstraint("retained_quantity >= 0", name="ck_machinery_repair_part_disposition_retained_nonnegative"),
        sa.CheckConstraint(
            "installed_quantity + scrapped_quantity + retained_quantity > 0",
            name="ck_machinery_repair_part_disposition_positive_total",
        ),
        sa.CheckConstraint("length(trim(notes)) > 0", name="ck_machinery_repair_part_disposition_notes"),
    )
    op.create_index(
        "ix_machinery_repair_part_disposition_employee_time",
        "machinery_repair_part_dispositions",
        ["company_id", "recorded_by_employee_id", "recorded_at"],
    )
    op.execute("""
        CREATE FUNCTION prevent_machinery_repair_part_disposition_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Machinery repair part dispositions are append-only'
                USING ERRCODE = '55000';
        END;
        $$;
    """)
    op.execute("""
        CREATE TRIGGER trg_machinery_repair_part_disposition_append_only
        BEFORE UPDATE OR DELETE ON machinery_repair_part_dispositions
        FOR EACH ROW EXECUTE FUNCTION prevent_machinery_repair_part_disposition_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_machinery_repair_part_disposition_append_only "
        "ON machinery_repair_part_dispositions"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_repair_part_disposition_mutation()")
    op.drop_index(
        "ix_machinery_repair_part_disposition_employee_time",
        table_name="machinery_repair_part_dispositions",
    )
    op.drop_table("machinery_repair_part_dispositions")
