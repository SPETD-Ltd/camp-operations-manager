"""add machinery maintenance completion findings

Revision ID: a91d6f4c2e80
Revises: c84f1a7d9e20
Create Date: 2026-12-19
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "a91d6f4c2e80"
down_revision: Union[str, Sequence[str], None] = "c84f1a7d9e20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_maintenance_findings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("maintenance_event_id", sa.Uuid(), nullable=False),
        sa.Column("finding_type", sa.String(length=24), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("finding_type IN ('observation', 'recommendation', 'follow_up')", name="ck_machinery_maintenance_finding_type"),
        sa.CheckConstraint("length(trim(title)) > 0", name="ck_machinery_maintenance_finding_title"),
        sa.CheckConstraint("length(trim(description)) > 0", name="ck_machinery_maintenance_finding_description"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["maintenance_event_id", "company_id"], ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"], name="fk_machinery_maintenance_finding_event_company"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_maintenance_finding_recorder_membership"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_finding_id_company"),
    )
    op.create_index("ix_machinery_maintenance_finding_event_time", "machinery_maintenance_findings",
        ["company_id", "maintenance_event_id", "created_at"])
    op.execute("""
        CREATE FUNCTION prevent_machinery_maintenance_finding_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $function$
        BEGIN
            RAISE EXCEPTION 'machinery maintenance findings are append-only'
                USING ERRCODE = '55000';
        END;
        $function$
    """)
    op.execute("""
        CREATE TRIGGER trg_machinery_maintenance_findings_immutable
        BEFORE UPDATE OR DELETE ON machinery_maintenance_findings
        FOR EACH ROW EXECUTE FUNCTION prevent_machinery_maintenance_finding_mutation()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_machinery_maintenance_findings_immutable ON machinery_maintenance_findings")
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_maintenance_finding_mutation()")
    op.drop_index("ix_machinery_maintenance_finding_event_time", table_name="machinery_maintenance_findings")
    op.drop_table("machinery_maintenance_findings")
