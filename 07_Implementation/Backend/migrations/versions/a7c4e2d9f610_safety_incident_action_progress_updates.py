"""add append-only corrective action progress updates

Revision ID: a7c4e2d9f610
Revises: f2a8c4d1e690
Create Date: 2026-12-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a7c4e2d9f610"
down_revision: Union[str, Sequence[str], None] = "f2a8c4d1e690"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_incident_action_progress_updates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("action_id", sa.Uuid(), nullable=False),
        sa.Column("progress_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("progress_summary", sa.Text(), nullable=False),
        sa.Column("blockers", sa.Text(), nullable=True),
        sa.Column("next_steps", sa.Text(), nullable=True),
        sa.Column("reported_by_employee_id", sa.Uuid(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.CheckConstraint("length(trim(progress_summary)) > 0", name="ck_safety_incident_action_progress_summary_nonempty"),
        sa.CheckConstraint("blockers IS NULL OR length(trim(blockers)) > 0", name="ck_safety_incident_action_progress_blockers_nonempty"),
        sa.CheckConstraint("next_steps IS NULL OR length(trim(next_steps)) > 0", name="ck_safety_incident_action_progress_next_steps_nonempty"),
        sa.ForeignKeyConstraint(["action_id", "company_id", "incident_id"], ["safety_incident_actions.id", "safety_incident_actions.company_id", "safety_incident_actions.incident_id"], name="fk_safety_incident_action_progress_action_scope"),
        sa.ForeignKeyConstraint(["reported_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_action_progress_employee_scope"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_action_progress_actor_membership"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_safety_incident_action_progress_timeline",
        "safety_incident_action_progress_updates",
        ["company_id", "incident_id", "action_id", "progress_at", "id"],
    )
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'corrective_action_due_date_changed', 'corrective_action_verification_recorded', 'corrective_action_assignment_changed', 'corrective_action_progress_recorded', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'investigation_concluded', 'resolved', 'closed')",
    )
    op.execute("""
        CREATE FUNCTION prevent_safety_incident_action_progress_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'Safety incident corrective action progress history is append-only';
        END;
        $$ LANGUAGE plpgsql
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_incident_action_progress_append_only
        BEFORE UPDATE OR DELETE ON safety_incident_action_progress_updates
        FOR EACH ROW EXECUTE FUNCTION prevent_safety_incident_action_progress_mutation()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_action_progress_append_only ON safety_incident_action_progress_updates")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_incident_action_progress_mutation()")
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'corrective_action_due_date_changed', 'corrective_action_verification_recorded', 'corrective_action_assignment_changed', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'investigation_concluded', 'resolved', 'closed')",
    )
    op.drop_index("ix_safety_incident_action_progress_timeline", table_name="safety_incident_action_progress_updates")
    op.drop_table("safety_incident_action_progress_updates")
