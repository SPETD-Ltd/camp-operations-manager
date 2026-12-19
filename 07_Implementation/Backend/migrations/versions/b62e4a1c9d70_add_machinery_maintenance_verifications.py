"""add machinery maintenance completion verifications

Revision ID: b62e4a1c9d70
Revises: a91d6f4c2e80
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b62e4a1c9d70"
down_revision: Union[str, Sequence[str], None] = "a91d6f4c2e80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_maintenance_verifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("maintenance_event_id", sa.Uuid(), nullable=False),
        sa.Column("verification_result", sa.String(length=24), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("verified_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "verification_result IN ('accepted', 'rework_required')",
            name="ck_machinery_maintenance_verification_result",
        ),
        sa.CheckConstraint(
            "verification_result <> 'rework_required' OR length(trim(note)) > 0",
            name="ck_machinery_maintenance_verification_rework_note",
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_verification_event_company",
        ),
        sa.ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_verification_user_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "id", "company_id",
            name="uq_machinery_maintenance_verification_id_company",
        ),
    )
    op.create_index(
        "ix_machinery_maintenance_verification_event_time",
        "machinery_maintenance_verifications",
        ["company_id", "maintenance_event_id", "verified_at"],
    )
    op.execute("""
        CREATE FUNCTION prevent_machinery_maintenance_verification_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $function$
        BEGIN
            RAISE EXCEPTION 'machinery maintenance verifications are append-only'
                USING ERRCODE = '55000';
        END;
        $function$
    """)
    op.execute("""
        CREATE TRIGGER trg_machinery_maintenance_verifications_immutable
        BEFORE UPDATE OR DELETE ON machinery_maintenance_verifications
        FOR EACH ROW EXECUTE FUNCTION prevent_machinery_maintenance_verification_mutation()
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_machinery_maintenance_verifications_immutable "
        "ON machinery_maintenance_verifications"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_maintenance_verification_mutation()")
    op.drop_index(
        "ix_machinery_maintenance_verification_event_time",
        table_name="machinery_maintenance_verifications",
    )
    op.drop_table("machinery_maintenance_verifications")
