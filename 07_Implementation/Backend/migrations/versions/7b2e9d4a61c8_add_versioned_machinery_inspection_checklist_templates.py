"""add versioned machinery inspection checklist templates

Revision ID: 7b2e9d4a61c8
Revises: d4a7b91e2c63
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "7b2e9d4a61c8"
down_revision: Union[str, Sequence[str], None] = "d4a7b91e2c63"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_inspection_checklist_templates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("template_code", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("inspection_type", sa.String(length=30), nullable=False),
        sa.Column("machinery_category_id", sa.Uuid(), nullable=True),
        sa.Column("machinery_type_id", sa.Uuid(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("items", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("(machinery_category_id IS NOT NULL) <> (machinery_type_id IS NOT NULL)", name="ck_machinery_inspection_template_single_scope"),
        sa.CheckConstraint("jsonb_typeof(items) = 'array' AND jsonb_array_length(items) BETWEEN 1 AND 100", name="ck_machinery_inspection_template_items"),
        sa.CheckConstraint("version >= 1", name="ck_machinery_inspection_template_version"),
        sa.CheckConstraint("template_code = upper(template_code)", name="ck_machinery_inspection_template_code_upper"),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_machinery_inspection_template_name_nonempty"),
        sa.CheckConstraint("inspection_type IN ('pre_start', 'transfer', 'post_breakdown', 'post_repair', 'periodic', 'condition', 'other')", name="ck_machinery_inspection_template_type"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_machinery_inspection_template_company"),
        sa.ForeignKeyConstraint(["machinery_category_id", "company_id"], ["machinery_categories.id", "machinery_categories.company_id"], name="fk_machinery_inspection_template_category_company"),
        sa.ForeignKeyConstraint(["machinery_type_id", "company_id"], ["machinery_types.id", "machinery_types.company_id"], name="fk_machinery_inspection_template_type_company"),
        sa.ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_inspection_template_creator_membership"),
        sa.PrimaryKeyConstraint("id", name="pk_machinery_inspection_checklist_templates"),
        sa.UniqueConstraint("id", "company_id", "version", name="uq_machinery_inspection_template_id_company_version"),
        sa.UniqueConstraint("company_id", "template_code", "version", name="uq_machinery_inspection_template_code_version"),
    )
    op.create_index(
        "ix_machinery_inspection_template_scope",
        "machinery_inspection_checklist_templates",
        ["company_id", "machinery_category_id", "machinery_type_id", "inspection_type", "is_active"],
    )
    op.add_column("machinery_inspections", sa.Column("checklist_template_id", sa.Uuid(), nullable=True))
    op.add_column("machinery_inspections", sa.Column("checklist_template_version", sa.Integer(), nullable=True))
    op.create_check_constraint(
        "ck_machinery_inspection_template_reference_pair",
        "machinery_inspections",
        "(checklist_template_id IS NULL) = (checklist_template_version IS NULL)",
    )
    op.create_foreign_key(
        "fk_machinery_inspection_checklist_template_version",
        "machinery_inspections",
        "machinery_inspection_checklist_templates",
        ["checklist_template_id", "company_id", "checklist_template_version"],
        ["id", "company_id", "version"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_machinery_inspection_checklist_template_version", "machinery_inspections", type_="foreignkey")
    op.drop_constraint("ck_machinery_inspection_template_reference_pair", "machinery_inspections", type_="check")
    op.drop_column("machinery_inspections", "checklist_template_version")
    op.drop_column("machinery_inspections", "checklist_template_id")
    op.drop_index("ix_machinery_inspection_template_scope", table_name="machinery_inspection_checklist_templates")
    op.drop_table("machinery_inspection_checklist_templates")
