"""add external machinery service records

Revision ID: 9c4f2a7e1b63
Revises: 7b2e9d4a61c8
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9c4f2a7e1b63"
down_revision: Union[str, Sequence[str], None] = "7b2e9d4a61c8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_external_service_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("machinery_asset_id", sa.Uuid(), nullable=False),
        sa.Column("service_type", sa.String(length=30), nullable=False),
        sa.Column("provider_type", sa.String(length=30), nullable=False),
        sa.Column("provider_name", sa.String(length=180), nullable=False),
        sa.Column("provider_contact_name", sa.String(length=160), nullable=True),
        sa.Column("provider_phone", sa.String(length=50), nullable=True),
        sa.Column("provider_email", sa.String(length=254), nullable=True),
        sa.Column("service_reference", sa.String(length=120), nullable=True),
        sa.Column("invoice_reference", sa.String(length=120), nullable=True),
        sa.Column("service_date", sa.Date(), nullable=False),
        sa.Column("service_completed_at", sa.Date(), nullable=True),
        sa.Column("meter_type", sa.String(length=20), nullable=True),
        sa.Column("meter_reading_value", sa.Numeric(16, 2), nullable=True),
        sa.Column("meter_unit", sa.String(length=20), nullable=True),
        sa.Column("work_performed", sa.Text(), nullable=False),
        sa.Column("findings", sa.Text(), nullable=True),
        sa.Column("recommendations", sa.Text(), nullable=True),
        sa.Column("follow_up_due_date", sa.Date(), nullable=True),
        sa.Column("service_cost", sa.Numeric(14, 2), nullable=True),
        sa.Column("currency_code", sa.String(length=3), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("service_type IN ('scheduled_service', 'repair', 'inspection', 'warranty', 'recall', 'other')", name="ck_machinery_external_service_type"),
        sa.CheckConstraint("provider_type IN ('dealer', 'workshop', 'manufacturer', 'mobile_mechanic', 'other')", name="ck_machinery_external_service_provider_type"),
        sa.CheckConstraint("length(trim(provider_name)) > 0", name="ck_machinery_external_service_provider_name"),
        sa.CheckConstraint("length(trim(work_performed)) > 0", name="ck_machinery_external_service_work"),
        sa.CheckConstraint("service_cost IS NULL OR service_cost >= 0", name="ck_machinery_external_service_cost_nonnegative"),
        sa.CheckConstraint("service_completed_at IS NULL OR service_completed_at >= service_date", name="ck_machinery_external_service_completion_order"),
        sa.CheckConstraint("meter_reading_value IS NULL OR meter_reading_value >= 0", name="ck_machinery_external_service_meter_nonnegative"),
        sa.CheckConstraint("(meter_reading_value IS NULL AND meter_type IS NULL AND meter_unit IS NULL) OR (meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer') AND ((meter_type = 'hour_meter' AND meter_unit = 'hours') OR (meter_type = 'odometer' AND meter_unit = 'km')))", name="ck_machinery_external_service_meter_pair"),
        sa.CheckConstraint("currency_code IS NULL OR currency_code ~ '^[A-Z]{3}$'", name="ck_machinery_external_service_currency"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_machinery_external_service_company"),
        sa.ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_external_service_asset_company"),
        sa.ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_external_service_creator_membership"),
        sa.PrimaryKeyConstraint("id", name="pk_machinery_external_service_records"),
        sa.UniqueConstraint("id", "company_id", name="uq_machinery_external_service_id_company"),
    )
    op.create_index(
        "ix_machinery_external_service_asset_date",
        "machinery_external_service_records",
        ["company_id", "machinery_asset_id", "service_date", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_machinery_external_service_asset_date", table_name="machinery_external_service_records")
    op.drop_table("machinery_external_service_records")
