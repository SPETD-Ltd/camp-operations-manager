"""Add verified company emergency evacuation arrangements.

Revision ID: 8d2f6a1c4e90
Revises: 7c4e1a9d2b60
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8d2f6a1c4e90"
down_revision: Union[str, Sequence[str], None] = "7c4e1a9d2b60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_emergency_evacuation_arrangements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("arrangement_type", sa.String(length=30), nullable=False),
        sa.Column("arrangement_name", sa.String(length=200), nullable=False),
        sa.Column("provider_name", sa.String(length=200), nullable=True),
        sa.Column("service_or_contract_reference", sa.String(length=500), nullable=True),
        sa.Column("primary_emergency_number", sa.String(length=80), nullable=True),
        sa.Column("alternative_emergency_number", sa.String(length=80), nullable=True),
        sa.Column("operational_contact", sa.String(length=200), nullable=True),
        sa.Column("activation_instructions", sa.Text(), nullable=True),
        sa.Column("coverage_or_limitations", sa.Text(), nullable=True),
        sa.Column("company_coverage_details", sa.Text(), nullable=True),
        sa.Column("verification_status", sa.String(length=20), server_default="unverified", nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("verification_evidence", sa.Text(), nullable=True),
        sa.Column("provider_confirmed_by", sa.String(length=200), nullable=True),
        sa.Column("provider_confirmation_reference", sa.String(length=500), nullable=True),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("review_due_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("arrangement_type IN ('medical', 'helicopter', 'ground_transport', 'marine_transport', 'other')", name="ck_safety_evacuation_arrangement_type"),
        sa.CheckConstraint("verification_status IN ('unverified', 'verified', 'review_required', 'retired')", name="ck_safety_evacuation_arrangement_status"),
        sa.CheckConstraint("length(trim(arrangement_name)) > 0", name="ck_safety_evacuation_arrangement_name"),
        sa.CheckConstraint("(verification_status = 'verified' AND verified_at IS NOT NULL AND verified_by_user_id IS NOT NULL AND verification_evidence IS NOT NULL AND length(trim(verification_evidence)) > 0 AND provider_confirmed_by IS NOT NULL AND length(trim(provider_confirmed_by)) > 0 AND provider_confirmation_reference IS NOT NULL AND length(trim(provider_confirmation_reference)) > 0 AND provider_name IS NOT NULL AND length(trim(provider_name)) > 0 AND activation_instructions IS NOT NULL AND length(trim(activation_instructions)) > 0) OR verification_status <> 'verified'", name="ck_safety_evacuation_arrangement_verified_evidence"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["verified_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_evacuation_arrangement_verifier_membership"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_safety_evacuation_arrangement_company_type_status", "safety_emergency_evacuation_arrangements", ["company_id", "arrangement_type", "verification_status"])
    op.create_index("ix_safety_evacuation_arrangement_company_review", "safety_emergency_evacuation_arrangements", ["company_id", "review_due_date"])
    op.create_index("ix_safety_evacuation_arrangement_company_validity", "safety_emergency_evacuation_arrangements", ["company_id", "valid_until"])


def downgrade() -> None:
    op.drop_index("ix_safety_evacuation_arrangement_company_validity", table_name="safety_emergency_evacuation_arrangements")
    op.drop_index("ix_safety_evacuation_arrangement_company_review", table_name="safety_emergency_evacuation_arrangements")
    op.drop_index("ix_safety_evacuation_arrangement_company_type_status", table_name="safety_emergency_evacuation_arrangements")
    op.drop_table("safety_emergency_evacuation_arrangements")
