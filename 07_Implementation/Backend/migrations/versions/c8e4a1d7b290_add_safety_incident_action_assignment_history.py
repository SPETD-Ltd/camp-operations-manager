"""add corrective action assignment history

Revision ID: c8e4a1d7b290
Revises: b6d9e2f4a810
Create Date: 2026-12-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c8e4a1d7b290"
down_revision: Union[str, Sequence[str], None] = "b6d9e2f4a810"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_incident_action_assignment_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("action_id", sa.Uuid(), nullable=False),
        sa.Column("previous_employee_id", sa.Uuid(), nullable=True),
        sa.Column("new_employee_id", sa.Uuid(), nullable=True),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_incident_action_assignment_company"),
        sa.ForeignKeyConstraint(["action_id", "company_id", "incident_id"], ["safety_incident_actions.id", "safety_incident_actions.company_id", "safety_incident_actions.incident_id"], name="fk_safety_incident_action_assignment_action_scope"),
        sa.ForeignKeyConstraint(["previous_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_action_assignment_previous_employee"),
        sa.ForeignKeyConstraint(["new_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_action_assignment_new_employee"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_action_assignment_actor_membership"),
        sa.CheckConstraint("previous_employee_id IS DISTINCT FROM new_employee_id", name="ck_safety_incident_action_assignment_changed"),
        sa.CheckConstraint("length(trim(details)) > 0", name="ck_safety_incident_action_assignment_details_nonempty"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_incident_action_assignment_events"),
    )
    op.create_index("ix_safety_incident_action_assignment_timeline", "safety_incident_action_assignment_events", ["company_id", "incident_id", "action_id", "event_at", "id"])
    op.execute("""CREATE FUNCTION prevent_safety_incident_action_assignment_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Safety incident action assignment history is append-only'; END; $$""")
    op.execute("""CREATE TRIGGER trg_safety_incident_action_assignment_events_append_only BEFORE UPDATE OR DELETE ON safety_incident_action_assignment_events FOR EACH ROW EXECUTE FUNCTION prevent_safety_incident_action_assignment_mutation()""")
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported','acknowledged','investigation_started','status_changed','assignment_changed','note_added','evidence_linked','corrective_action_created','corrective_action_status_changed','corrective_action_completed','corrective_action_verification_recorded','corrective_action_assignment_changed','finding_recorded','finding_review_recorded','finding_superseded','investigation_concluded','resolved','closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported','acknowledged','investigation_started','status_changed','assignment_changed','note_added','evidence_linked','corrective_action_created','corrective_action_status_changed','corrective_action_completed','corrective_action_verification_recorded','finding_recorded','finding_review_recorded','finding_superseded','investigation_concluded','resolved','closed')",
    )
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_action_assignment_events_append_only ON safety_incident_action_assignment_events")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_incident_action_assignment_mutation()")
    op.drop_index("ix_safety_incident_action_assignment_timeline", table_name="safety_incident_action_assignment_events")
    op.drop_table("safety_incident_action_assignment_events")
