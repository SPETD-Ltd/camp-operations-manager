"""add independent corrective action effectiveness verification

Revision ID: b6d9e2f4a810
Revises: a4c8e2d6f190
Create Date: 2026-12-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b6d9e2f4a810"
down_revision: Union[str, Sequence[str], None] = "a4c8e2d6f190"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("safety_incident_events", "event_type", existing_type=sa.String(length=30), type_=sa.String(length=50), existing_nullable=False)
    op.create_unique_constraint(
        "uq_safety_incident_action_scope",
        "safety_incident_actions",
        ["id", "company_id", "incident_id"],
    )
    op.create_table(
        "safety_incident_action_verifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("action_id", sa.Uuid(), nullable=False),
        sa.Column("outcome", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified_by_employee_id", sa.Uuid(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_incident_action_verification_company"),
        sa.ForeignKeyConstraint(["action_id", "company_id", "incident_id"], ["safety_incident_actions.id", "safety_incident_actions.company_id", "safety_incident_actions.incident_id"], name="fk_safety_incident_action_verification_action_scope"),
        sa.ForeignKeyConstraint(["verified_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_action_verification_employee_scope"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_action_verification_actor_membership"),
        sa.CheckConstraint("outcome IN ('effective', 'ineffective', 'requires_follow_up')", name="ck_safety_incident_action_verification_outcome"),
        sa.CheckConstraint("length(trim(notes)) > 0", name="ck_safety_incident_action_verification_notes_nonempty"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_incident_action_verifications"),
    )
    op.create_index(
        "ix_safety_incident_action_verification_timeline",
        "safety_incident_action_verifications",
        ["company_id", "incident_id", "action_id", "verified_at", "id"],
    )
    op.execute("""CREATE FUNCTION prevent_safety_incident_action_verification_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Safety incident action verifications are append-only'; END; $$""")
    op.execute("""CREATE TRIGGER trg_safety_incident_action_verifications_append_only BEFORE UPDATE OR DELETE ON safety_incident_action_verifications FOR EACH ROW EXECUTE FUNCTION prevent_safety_incident_action_verification_mutation()""")
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported','acknowledged','investigation_started','status_changed','assignment_changed','note_added','evidence_linked','corrective_action_created','corrective_action_status_changed','corrective_action_completed','corrective_action_verification_recorded','finding_recorded','finding_review_recorded','finding_superseded','investigation_concluded','resolved','closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported','acknowledged','investigation_started','status_changed','assignment_changed','note_added','evidence_linked','corrective_action_created','corrective_action_status_changed','corrective_action_completed','finding_recorded','finding_review_recorded','finding_superseded','investigation_concluded','resolved','closed')",
    )
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_action_verifications_append_only ON safety_incident_action_verifications")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_incident_action_verification_mutation()")
    op.drop_index("ix_safety_incident_action_verification_timeline", table_name="safety_incident_action_verifications")
    op.drop_table("safety_incident_action_verifications")
    op.drop_constraint("uq_safety_incident_action_scope", "safety_incident_actions", type_="unique")
    op.alter_column("safety_incident_events", "event_type", existing_type=sa.String(length=50), type_=sa.String(length=30), existing_nullable=False)
