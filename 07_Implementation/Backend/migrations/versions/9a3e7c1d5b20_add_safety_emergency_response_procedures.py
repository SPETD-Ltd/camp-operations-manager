"""Add versioned emergency response procedures with explicit approval evidence.

Revision ID: 9a3e7c1d5b20
Revises: 8d2f6a1c4e90
"""
from alembic import op
import sqlalchemy as sa

revision = "9a3e7c1d5b20"
down_revision = "8d2f6a1c4e90"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "safety_emergency_response_procedures",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("procedure_type", sa.String(length=40), nullable=False),
        sa.Column("procedure_name", sa.String(length=200), nullable=False),
        sa.Column("version_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("scope_or_location", sa.String(length=300), nullable=True),
        sa.Column("procedure_content", sa.Text(), nullable=False),
        sa.Column("approval_status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("review_due_date", sa.Date(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("approval_evidence", sa.Text(), nullable=True),
        sa.Column("approval_reference", sa.String(length=500), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("procedure_type IN ('fire', 'tsunami', 'medical_emergency', 'evacuation', 'communications_failure', 'severe_weather', 'security', 'other')", name="ck_safety_emergency_procedure_type"),
        sa.CheckConstraint("approval_status IN ('draft', 'unverified', 'approved', 'review_required', 'retired')", name="ck_safety_emergency_procedure_status"),
        sa.CheckConstraint("length(trim(procedure_name)) > 0 AND length(trim(procedure_content)) > 0", name="ck_safety_emergency_procedure_content"),
        sa.CheckConstraint("version_number > 0", name="ck_safety_emergency_procedure_version"),
        sa.CheckConstraint("(approval_status = 'approved' AND approved_at IS NOT NULL AND approved_by_user_id IS NOT NULL AND approval_evidence IS NOT NULL AND length(trim(approval_evidence)) > 0 AND approval_reference IS NOT NULL AND length(trim(approval_reference)) > 0) OR approval_status <> 'approved'", name="ck_safety_emergency_procedure_approval_evidence"),
        sa.CheckConstraint("review_due_date IS NULL OR effective_from IS NULL OR review_due_date >= effective_from", name="ck_safety_emergency_procedure_review_date"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_emergency_procedure_company"),
        sa.ForeignKeyConstraint(["approved_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_emergency_procedure_approver_membership"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_emergency_response_procedures"),
    )
    op.create_index("uq_safety_emergency_procedure_company_version", "safety_emergency_response_procedures", ["company_id", "procedure_type", "procedure_name", "version_number"], unique=True)
    op.create_index("ix_safety_emergency_procedure_company_status", "safety_emergency_response_procedures", ["company_id", "approval_status", "procedure_type"])
    op.create_index("ix_safety_emergency_procedure_company_review", "safety_emergency_response_procedures", ["company_id", "review_due_date"])


def downgrade() -> None:
    op.drop_index("ix_safety_emergency_procedure_company_review", table_name="safety_emergency_response_procedures")
    op.drop_index("ix_safety_emergency_procedure_company_status", table_name="safety_emergency_response_procedures")
    op.drop_index("uq_safety_emergency_procedure_company_version", table_name="safety_emergency_response_procedures")
    op.drop_table("safety_emergency_response_procedures")
