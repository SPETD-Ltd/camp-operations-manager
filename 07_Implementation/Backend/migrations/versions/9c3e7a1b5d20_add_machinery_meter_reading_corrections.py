"""add machinery meter reading corrections

Revision ID: 9c3e7a1b5d20
Revises: 8a6d3c2e9f41
Create Date: 2026-12-19
"""

from alembic import op
import sqlalchemy as sa


revision = "9c3e7a1b5d20"
down_revision = "8a6d3c2e9f41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "machinery_meter_reading_corrections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("original_reading_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("corrected_value", sa.Numeric(precision=16, scale=2), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "action IN ('corrected', 'voided')",
            name="ck_machinery_meter_correction_action",
        ),
        sa.CheckConstraint(
            "(action = 'corrected' AND corrected_value IS NOT NULL AND corrected_value >= 0) OR "
            "(action = 'voided' AND corrected_value IS NULL)",
            name="ck_machinery_meter_correction_value",
        ),
        sa.CheckConstraint(
            "length(trim(reason)) > 0",
            name="ck_machinery_meter_correction_reason",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"],
        ),
        sa.ForeignKeyConstraint(
            ["original_reading_id", "company_id"],
            ["machinery_meter_readings.id", "machinery_meter_readings.company_id"],
            name="fk_machinery_meter_correction_reading_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_meter_correction_recorder_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "company_id", name="uq_machinery_meter_correction_id_company"),
        sa.UniqueConstraint("original_reading_id", name="uq_machinery_meter_correction_original"),
    )
    op.create_index(
        "ix_machinery_meter_correction_company_reading",
        "machinery_meter_reading_corrections",
        ["company_id", "original_reading_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_machinery_meter_correction_company_reading",
        table_name="machinery_meter_reading_corrections",
    )
    op.drop_table("machinery_meter_reading_corrections")
