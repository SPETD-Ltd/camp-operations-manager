"""Allow emergency contact notification events in incident timeline.

Revision ID: b4c8d2e6f190
Revises: 9a3e7c1d5b20
"""
from alembic import op

revision = "b4c8d2e6f190"
down_revision = "9a3e7c1d5b20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'corrective_action_due_date_changed', 'corrective_action_verification_recorded', 'corrective_action_assignment_changed', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'emergency_contact_notified', 'investigation_concluded', 'closure_review_recorded', 'reopened', 'resolved', 'closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'corrective_action_due_date_changed', 'corrective_action_verification_recorded', 'corrective_action_assignment_changed', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'investigation_concluded', 'closure_review_recorded', 'reopened', 'resolved', 'closed')",
    )
}
