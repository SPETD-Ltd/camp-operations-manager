"""add machinery maintenance parts issue attribution

Revision ID: c84f1a7d9e20
Revises: 6d3f8a2c1b90
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c84f1a7d9e20"
down_revision: Union[str, Sequence[str], None] = "6d3f8a2c1b90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = "8a6d3c2e9f41"


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_machinery_maintenance_event_id_company_asset",
        "machinery_maintenance_events",
        ["id", "company_id", "machinery_asset_id"],
    )
    op.create_table(
        "machinery_maintenance_part_issues",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("maintenance_event_id", sa.Uuid(), nullable=False),
        sa.Column("machinery_asset_id", sa.Uuid(), nullable=False),
        sa.Column("stock_issue_id", sa.Uuid(), nullable=False),
        sa.Column("stock_transaction_line_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("source_location_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=True),
        sa.Column("issued_to_employee_id", sa.Uuid(), nullable=False),
        sa.Column("issued_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("quantity", sa.Numeric(16, 3), nullable=False),
        sa.Column("unit", sa.String(length=30), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_machinery_maintenance_part_issue_quantity_positive"),
        sa.CheckConstraint("length(trim(unit)) > 0", name="ck_machinery_maintenance_part_issue_unit_nonempty"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_machinery_maintenance_part_issue_company"),
        sa.ForeignKeyConstraint(
            ["maintenance_event_id", "company_id", "machinery_asset_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id", "machinery_maintenance_events.machinery_asset_id"],
            name="fk_machinery_maintenance_part_issue_event_asset_company",
        ),
        sa.ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_maintenance_part_issue_stock_issue_company",
        ),
        sa.ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_maintenance_part_issue_stock_line_company",
        ),
        sa.ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_maintenance_part_issue_item_company",
        ),
        sa.ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_maintenance_part_issue_location_company",
        ),
        sa.ForeignKeyConstraint(
            ["issued_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_maintenance_part_issue_recipient_company",
        ),
        sa.ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_part_issue_issuer_membership",
        ),
        sa.ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_maintenance_part_issue_project_company",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_part_issue_creator_membership",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_machinery_maintenance_part_issues"),
        sa.UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_part_issue_id_company"),
        sa.UniqueConstraint("stock_transaction_line_id", name="uq_machinery_maintenance_part_issue_stock_line"),
    )
    op.create_index(
        "ix_machinery_maintenance_part_issue_event_time",
        "machinery_maintenance_part_issues",
        ["company_id", "maintenance_event_id", "issued_at"],
    )
    op.create_index(
        "ix_machinery_maintenance_part_issue_asset_time",
        "machinery_maintenance_part_issues",
        ["company_id", "machinery_asset_id", "issued_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_machinery_maintenance_part_issue_asset_time", table_name="machinery_maintenance_part_issues")
    op.drop_index("ix_machinery_maintenance_part_issue_event_time", table_name="machinery_maintenance_part_issues")
    op.drop_table("machinery_maintenance_part_issues")
    op.drop_constraint("uq_machinery_maintenance_event_id_company_asset", "machinery_maintenance_events", type_="unique")
