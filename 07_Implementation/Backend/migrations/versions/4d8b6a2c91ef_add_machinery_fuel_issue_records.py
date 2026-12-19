"""add inventory-linked machinery fuel issue records

Revision ID: 4d8b6a2c91ef
Revises: 9c4f2a7e1b63
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4d8b6a2c91ef"
down_revision: Union[str, Sequence[str], None] = "9c4f2a7e1b63"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_fuel_issues",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("machinery_asset_id", sa.Uuid(), nullable=False),
        sa.Column("stock_issue_id", sa.Uuid(), nullable=False),
        sa.Column("stock_transaction_line_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("source_location_id", sa.Uuid(), nullable=False),
        sa.Column("camp_id", sa.Uuid(), nullable=True),
        sa.Column("project_id", sa.Uuid(), nullable=True),
        sa.Column("operator_employee_id", sa.Uuid(), nullable=False),
        sa.Column("issued_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("quantity_litres", sa.Numeric(16, 3), nullable=False),
        sa.Column("meter_type", sa.String(length=20), nullable=True),
        sa.Column("meter_reading_value", sa.Numeric(16, 2), nullable=True),
        sa.Column("measurement_method", sa.String(length=20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quantity_litres > 0", name="ck_machinery_fuel_issue_quantity_positive"),
        sa.CheckConstraint("meter_reading_value IS NULL OR meter_reading_value >= 0", name="ck_machinery_fuel_issue_meter_nonnegative"),
        sa.CheckConstraint("(meter_reading_value IS NULL AND meter_type IS NULL) OR (meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer'))", name="ck_machinery_fuel_issue_meter_pair"),
        sa.CheckConstraint("measurement_method IN ('metered', 'manual')", name="ck_machinery_fuel_issue_measurement_method"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_machinery_fuel_issue_company"),
        sa.ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_fuel_issue_asset_company"),
        sa.ForeignKeyConstraint(["stock_issue_id", "company_id"], ["inventory_stock_issues.id", "inventory_stock_issues.company_id"], name="fk_machinery_fuel_issue_stock_issue_company"),
        sa.ForeignKeyConstraint(["stock_transaction_line_id", "company_id"], ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"], name="fk_machinery_fuel_issue_stock_line_company"),
        sa.ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_machinery_fuel_issue_item_company"),
        sa.ForeignKeyConstraint(["source_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_machinery_fuel_issue_location_company"),
        sa.ForeignKeyConstraint(["operator_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_fuel_issue_operator_company"),
        sa.ForeignKeyConstraint(["issued_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_fuel_issue_issuer_membership"),
        sa.ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_machinery_fuel_issue_project_company"),
        sa.ForeignKeyConstraint(["camp_id", "company_id"], ["sites.id", "sites.company_id"], name="fk_machinery_fuel_issue_camp_company"),
        sa.ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_fuel_issue_creator_membership"),
        sa.PrimaryKeyConstraint("id", name="pk_machinery_fuel_issues"),
        sa.UniqueConstraint("id", "company_id", name="uq_machinery_fuel_issue_id_company"),
        sa.UniqueConstraint("stock_transaction_line_id", name="uq_machinery_fuel_issue_stock_line"),
    )
    op.create_index(
        "ix_machinery_fuel_issue_asset_time",
        "machinery_fuel_issues",
        ["company_id", "machinery_asset_id", "issued_at"],
    )
    op.create_index(
        "ix_machinery_fuel_issue_operator_time",
        "machinery_fuel_issues",
        ["company_id", "operator_employee_id", "issued_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_machinery_fuel_issue_operator_time", table_name="machinery_fuel_issues")
    op.drop_index("ix_machinery_fuel_issue_asset_time", table_name="machinery_fuel_issues")
    op.drop_table("machinery_fuel_issues")
