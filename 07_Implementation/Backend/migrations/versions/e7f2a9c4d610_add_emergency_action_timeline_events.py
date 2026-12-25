"""Allow append-only emergency action events on safety incident timelines.

Revision ID: e7f2a9c4d610
Revises: d6e8f1a3c5b7
"""
from alembic import op

revision = "e7f2a9c4d610"
down_revision = "d6e8f1a3c5b7"
branch_labels = None
depends_on = None

EVENT_TYPES = (
    "'reported', 'acknowledged', 'investigation_started', 'status_changed', "
    "'assignment_changed', 'note_added', 'evidence_linked', "
    "'corrective_action_created', 'corrective_action_status_changed', "
    "'corrective_action_completed', 'corrective_action_due_date_changed', "
    "'corrective_action_verification_recorded', 'corrective_action_assignment_changed', "
    "'finding_recorded', 'finding_review_recorded', 'finding_superseded', "
    "'emergency_contact_notified', 'emergency_action_recorded', "
    "'investigation_concluded', 'closure_review_recorded', 'reopened', 'resolved', 'closed'"
)

def upgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        f"event_type IN ({EVENT_TYPES})",
    )

def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN (" + EVENT_TYPES.replace("'emergency_action_recorded', ", "") + ")",
    )
