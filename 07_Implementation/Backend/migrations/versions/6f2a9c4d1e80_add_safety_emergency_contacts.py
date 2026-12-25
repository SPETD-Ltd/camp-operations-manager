"""Add company-scoped emergency contact reference records.

Revision ID: 6f2a9c4d1e80
Revises: b8d3e6f1a920
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6f2a9c4d1e80"
down_revision: Union[str, Sequence[str], None] = "b8d3e6f1a920"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_emergency_contacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("contact_type", sa.String(length=30), nullable=False),
        sa.Column("contact_name", sa.String(length=200), nullable=False),
        sa.Column("organisation_name", sa.String(length=200), nullable=True),
        sa.Column("role_or_service", sa.String(length=200), nullable=True),
        sa.Column("phone_primary", sa.String(length=80), nullable=True),
        sa.Column("phone_alternative", sa.String(length=80), nullable=True),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("activation_instructions", sa.Text(), nullable=True),
        sa.Column("coverage_or_limitations", sa.Text(), nullable=True),
        sa.Column("verification_status", sa.String(length=20), server_default="unverified", nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("verification_evidence", sa.Text(), nullable=True),
        sa.Column("review_due_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("contact_type IN ('camp_management', 'medical', 'emergency_service', 'evacuation_operator', 'transport', 'other')", name="ck_safety_emergency_contact_type"),
        sa.CheckConstraint("verification_status IN ('unverified', 'verified', 'review_required', 'retired')", name="ck_safety_emergency_contact_verification_status"),
        sa.CheckConstraint("length(trim(contact_name)) > 0", name="ck_safety_emergency_contact_name"),
        sa.CheckConstraint("phone_primary IS NULL OR length(trim(phone_primary)) > 0", name="ck_safety_emergency_contact_phone"),
        sa.CheckConstraint("(verification_status = 'verified' AND verified_at IS NOT NULL AND verified_by_user_id IS NOT NULL AND verification_evidence IS NOT NULL AND length(trim(verification_evidence)) > 0) OR verification_status <> 'verified'", name="ck_safety_emergency_contact_verified_evidence"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["verified_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_emergency_contact_verifier_membership"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_safety_emergency_contact_company_type_status", "safety_emergency_contacts", ["company_id", "contact_type", "verification_status"])
    op.create_index("ix_safety_emergency_contact_company_review", "safety_emergency_contacts", ["company_id", "review_due_date"])


def downgrade() -> None:
    op.drop_index("ix_safety_emergency_contact_company_review", table_name="safety_emergency_contacts")
    op.drop_index("ix_safety_emergency_contact_company_type_status", table_name="safety_emergency_contacts")
    op.drop_table("safety_emergency_contacts")
