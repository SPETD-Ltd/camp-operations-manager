"""Add immutable formal safety incident closure reviews.

Revision ID: b8d3e6f1a920
Revises: a7c4e2d9f610
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b8d3e6f1a920"
down_revision: Union[str, Sequence[str], None] = "a7c4e2d9f610"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_incident_closure_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("reviewer_employee_id", sa.Uuid(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("findings_summary", sa.Text(), nullable=False),
        sa.Column("completed_actions_summary", sa.Text(), nullable=False),
        sa.Column("outstanding_actions_summary", sa.Text(), nullable=False),
        sa.Column("management_decision", sa.Text(), nullable=True),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.CheckConstraint("length(trim(findings_summary)) > 0", name="ck_safety_incident_closure_review_findings_nonempty"),
        sa.CheckConstraint("length(trim(completed_actions_summary)) > 0", name="ck_safety_incident_closure_review_completed_nonempty"),
        sa.CheckConstraint("length(trim(outstanding_actions_summary)) > 0", name="ck_safety_incident_closure_review_outstanding_nonempty"),
        sa.CheckConstraint("management_decision IS NULL OR length(trim(management_decision)) > 0", name="ck_safety_incident_closure_review_decision_nonempty"),
        sa.CheckConstraint(
            "management_decision IS NOT NULL OR lower(trim(outstanding_actions_summary)) IN ('none', 'nil', 'no outstanding actions')",
            name="ck_safety_incident_closure_review_outstanding_decision",
        ),
        sa.ForeignKeyConstraint(["incident_id", "company_id"], ["safety_incidents.id", "safety_incidents.company_id"], name="fk_safety_incident_closure_review_incident_scope"),
        sa.ForeignKeyConstraint(["reviewer_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_closure_review_employee_scope"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_closure_review_actor_membership"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("incident_id", name="uq_safety_incident_closure_review_once"),
    )
    op.create_index(
        "ix_safety_incident_closure_review_timeline",
        "safety_incident_closure_reviews",
        ["company_id", "incident_id", "reviewed_at", "id"],
    )
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'corrective_action_due_date_changed', 'corrective_action_verification_recorded', 'corrective_action_assignment_changed', 'corrective_action_progress_recorded', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'investigation_concluded', 'closure_review_recorded', 'resolved', 'closed')",
    )
    op.execute("""
        CREATE FUNCTION prevent_safety_incident_closure_review_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'Safety incident closure reviews are append-only';
        END;
        $$ LANGUAGE plpgsql
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_incident_closure_review_append_only
        BEFORE UPDATE OR DELETE ON safety_incident_closure_reviews
        FOR EACH ROW EXECUTE FUNCTION prevent_safety_incident_closure_review_mutation()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_closure_review_append_only ON safety_incident_closure_reviews")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_incident_closure_review_mutation()")
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'corrective_action_due_date_changed', 'corrective_action_verification_recorded', 'corrective_action_assignment_changed', 'corrective_action_progress_recorded', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'investigation_concluded', 'resolved', 'closed')",
    )
    op.drop_index("ix_safety_incident_closure_review_timeline", table_name="safety_incident_closure_reviews")
    op.drop_table("safety_incident_closure_reviews")
