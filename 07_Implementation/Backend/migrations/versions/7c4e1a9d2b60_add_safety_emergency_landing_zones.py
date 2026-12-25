"""Add company-scoped emergency landing-zone reference records.

Revision ID: 7c4e1a9d2b60
Revises: 6f2a9c4d1e80
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7c4e1a9d2b60"
down_revision: Union[str, Sequence[str], None] = "6f2a9c4d1e80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_emergency_landing_zones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("location_name", sa.String(length=200), nullable=False),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("access_information", sa.Text(), nullable=True),
        sa.Column("physical_description", sa.Text(), nullable=True),
        sa.Column("hazards_or_obstructions", sa.Text(), nullable=True),
        sa.Column("verification_status", sa.String(length=20), server_default="unverified", nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("verification_evidence", sa.Text(), nullable=True),
        sa.Column("operator_confirmed_by", sa.String(length=200), nullable=True),
        sa.Column("operator_confirmation_reference", sa.String(length=500), nullable=True),
        sa.Column("review_due_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("verification_status IN ('unverified', 'verified', 'review_required', 'retired')", name="ck_safety_landing_zone_verification_status"),
        sa.CheckConstraint("length(trim(location_name)) > 0", name="ck_safety_landing_zone_name"),
        sa.CheckConstraint("(latitude IS NULL AND longitude IS NULL) OR (latitude IS NOT NULL AND longitude IS NOT NULL AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)", name="ck_safety_landing_zone_coordinates_pair_range"),
        sa.CheckConstraint("(verification_status = 'verified' AND verified_at IS NOT NULL AND verified_by_user_id IS NOT NULL AND verification_evidence IS NOT NULL AND length(trim(verification_evidence)) > 0 AND operator_confirmed_by IS NOT NULL AND length(trim(operator_confirmed_by)) > 0 AND operator_confirmation_reference IS NOT NULL AND length(trim(operator_confirmation_reference)) > 0) OR verification_status <> 'verified'", name="ck_safety_landing_zone_verified_operator_evidence"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["verified_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_landing_zone_verifier_membership"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_safety_landing_zone_company_status", "safety_emergency_landing_zones", ["company_id", "verification_status"])
    op.create_index("ix_safety_landing_zone_company_name", "safety_emergency_landing_zones", ["company_id", "location_name"])


def downgrade() -> None:
    op.drop_index("ix_safety_landing_zone_company_name", table_name="safety_emergency_landing_zones")
    op.drop_index("ix_safety_landing_zone_company_status", table_name="safety_emergency_landing_zones")
    op.drop_table("safety_emergency_landing_zones")
