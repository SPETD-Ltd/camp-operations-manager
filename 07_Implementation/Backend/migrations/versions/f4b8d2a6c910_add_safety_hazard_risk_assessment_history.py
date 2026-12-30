"""add append-only safety hazard risk assessment history

Revision ID: f4b8d2a6c910
Revises: e2c7a9d4f610
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f4b8d2a6c910"
down_revision: Union[str, Sequence[str], None] = "e2c7a9d4f610"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_hazard_risk_assessment_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("hazard_id", sa.Uuid(), nullable=False),
        sa.Column("assessed_by_employee_id", sa.Uuid(), nullable=False),
        sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("inherent_likelihood", sa.Integer(), nullable=False),
        sa.Column("inherent_consequence", sa.Integer(), nullable=False),
        sa.Column("controls_considered", sa.Text(), nullable=False),
        sa.Column("residual_likelihood", sa.Integer(), nullable=False),
        sa.Column("residual_consequence", sa.Integer(), nullable=False),
        sa.Column("assessment_notes", sa.Text(), nullable=False),
        sa.Column("review_due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_hazard_risk_assessment_company"),
        sa.ForeignKeyConstraint(["hazard_id", "company_id"], ["safety_hazards.id", "safety_hazards.company_id"], name="fk_safety_hazard_risk_assessment_hazard_company"),
        sa.ForeignKeyConstraint(["assessed_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_hazard_risk_assessment_assessor_company"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_hazard_risk_assessment_actor_membership"),
        sa.CheckConstraint("inherent_likelihood BETWEEN 1 AND 5", name="ck_safety_hazard_risk_inherent_likelihood"),
        sa.CheckConstraint("inherent_consequence BETWEEN 1 AND 5", name="ck_safety_hazard_risk_inherent_consequence"),
        sa.CheckConstraint("residual_likelihood BETWEEN 1 AND 5", name="ck_safety_hazard_risk_residual_likelihood"),
        sa.CheckConstraint("residual_consequence BETWEEN 1 AND 5", name="ck_safety_hazard_risk_residual_consequence"),
        sa.CheckConstraint("length(trim(controls_considered)) > 0", name="ck_safety_hazard_risk_controls_nonempty"),
        sa.CheckConstraint("length(trim(assessment_notes)) > 0", name="ck_safety_hazard_risk_notes_nonempty"),
        sa.CheckConstraint("review_due_at IS NULL OR review_due_at >= assessed_at", name="ck_safety_hazard_risk_review_after_assessment"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_hazard_risk_assessment_events"),
    )
    op.create_index(
        "ix_safety_hazard_risk_assessment_timeline",
        "safety_hazard_risk_assessment_events",
        ["company_id", "hazard_id", "assessed_at", "id"],
    )
    op.execute("""
        CREATE FUNCTION prevent_safety_hazard_risk_assessment_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Safety hazard risk assessment history is append-only';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_hazard_risk_assessment_events_append_only
        BEFORE UPDATE OR DELETE ON safety_hazard_risk_assessment_events
        FOR EACH ROW EXECUTE FUNCTION prevent_safety_hazard_risk_assessment_mutation()
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_hazard_risk_assessment_events_no_truncate
        BEFORE TRUNCATE ON safety_hazard_risk_assessment_events
        FOR EACH STATEMENT EXECUTE FUNCTION prevent_safety_hazard_risk_assessment_mutation()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_safety_hazard_risk_assessment_events_no_truncate ON safety_hazard_risk_assessment_events")
    op.execute("DROP TRIGGER IF EXISTS trg_safety_hazard_risk_assessment_events_append_only ON safety_hazard_risk_assessment_events")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_hazard_risk_assessment_mutation()")
    op.drop_index("ix_safety_hazard_risk_assessment_timeline", table_name="safety_hazard_risk_assessment_events")
    op.drop_table("safety_hazard_risk_assessment_events")
