"""add explicit many-to-many machinery breakdown repair links

Revision ID: 7e2c9a4b1d60
Revises: 4c9e7a1d6b30
Create Date: 2026-12-19
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "7e2c9a4b1d60"
down_revision = "4c9e7a1d6b30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "machinery_breakdown_repairs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("breakdown_id", sa.Uuid(), nullable=False),
        sa.Column("repair_id", sa.Uuid(), nullable=False),
        sa.Column("machinery_asset_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_machinery_breakdown_repairs_company"),
        sa.ForeignKeyConstraint(
            ["breakdown_id", "company_id", "machinery_asset_id"],
            ["machinery_breakdowns.id", "machinery_breakdowns.company_id", "machinery_breakdowns.machinery_asset_id"],
            name="fk_machinery_breakdown_repair_breakdown_asset_company",
        ),
        sa.ForeignKeyConstraint(
            ["repair_id", "company_id", "machinery_asset_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"],
            name="fk_machinery_breakdown_repair_repair_asset_company",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("company_id", "breakdown_id", "repair_id", name="uq_machinery_breakdown_repair_pair"),
    )
    op.create_index(
        "ix_machinery_breakdown_repair_breakdown",
        "machinery_breakdown_repairs", ["company_id", "breakdown_id"], unique=False,
    )
    op.create_index(
        "ix_machinery_breakdown_repair_repair",
        "machinery_breakdown_repairs", ["company_id", "repair_id"], unique=False,
    )
    # Backfill the legacy one-to-many pointer so existing repair records retain
    # their breakdown relationship after the association table is introduced.
    op.execute(sa.text("""
        INSERT INTO machinery_breakdown_repairs
            (id, company_id, breakdown_id, repair_id, machinery_asset_id)
        SELECT gen_random_uuid(), company_id, breakdown_id, id, machinery_asset_id
        FROM machinery_repairs
        WHERE breakdown_id IS NOT NULL
    """))


def downgrade() -> None:
    op.drop_index("ix_machinery_breakdown_repair_repair", table_name="machinery_breakdown_repairs")
    op.drop_index("ix_machinery_breakdown_repair_breakdown", table_name="machinery_breakdown_repairs")
    op.drop_table("machinery_breakdown_repairs")
