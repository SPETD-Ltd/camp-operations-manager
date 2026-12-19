"""add explicit links from maintenance findings to formal defects

Revision ID: b4e8c1d7a620
Revises: a91d6f4c2e80
Create Date: 2026-12-19
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "b4e8c1d7a620"
down_revision: Union[str, Sequence[str], None] = "a91d6f4c2e80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_maintenance_finding_defect_links",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("finding_id", sa.Uuid(), nullable=False),
        sa.Column("defect_id", sa.Uuid(), nullable=False),
        sa.Column("linked_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("linked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["finding_id", "company_id"], ["machinery_maintenance_findings.id", "machinery_maintenance_findings.company_id"], name="fk_maintenance_finding_defect_link_finding_company"),
        sa.ForeignKeyConstraint(["defect_id", "company_id"], ["machinery_defects.id", "machinery_defects.company_id"], name="fk_maintenance_finding_defect_link_defect_company"),
        sa.ForeignKeyConstraint(["linked_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_maintenance_finding_defect_link_user_membership"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "company_id", name="uq_maintenance_finding_defect_link_id_company"),
        sa.UniqueConstraint("finding_id", "defect_id", "company_id", name="uq_maintenance_finding_defect_link_pair"),
    )
    op.create_index("ix_maintenance_finding_defect_link_finding", "machinery_maintenance_finding_defect_links", ["company_id", "finding_id", "linked_at"])
    op.create_index("ix_maintenance_finding_defect_link_defect", "machinery_maintenance_finding_defect_links", ["company_id", "defect_id"])
    op.execute("""
        CREATE FUNCTION prevent_machinery_maintenance_finding_defect_link_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $function$
        BEGIN
            RAISE EXCEPTION 'machinery maintenance finding defect links are append-only'
                USING ERRCODE = '55000';
        END;
        $function$
    """)
    op.execute("""
        CREATE TRIGGER trg_machinery_maintenance_finding_defect_links_immutable
        BEFORE UPDATE OR DELETE ON machinery_maintenance_finding_defect_links
        FOR EACH ROW EXECUTE FUNCTION prevent_machinery_maintenance_finding_defect_link_mutation()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_machinery_maintenance_finding_defect_links_immutable ON machinery_maintenance_finding_defect_links")
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_maintenance_finding_defect_link_mutation()")
    op.drop_index("ix_maintenance_finding_defect_link_defect", table_name="machinery_maintenance_finding_defect_links")
    op.drop_index("ix_maintenance_finding_defect_link_finding", table_name="machinery_maintenance_finding_defect_links")
    op.drop_table("machinery_maintenance_finding_defect_links")
