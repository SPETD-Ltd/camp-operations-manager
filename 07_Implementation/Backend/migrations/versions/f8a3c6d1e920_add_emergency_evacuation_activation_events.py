"""Allow append-only evacuation activation and cost-classification events.

Revision ID: f8a3c6d1e920
Revises: e7f2a9c4d610
"""
from alembic import op
revision = "f8a3c6d1e920"
down_revision = "e7f2a9c4d610"
branch_labels = None
depends_on = None
EVENT_TYPES = (
    "'reported', 'acknowledged', 'investigation_started', 'status_changed', "
    "'assignment_changed', 'note_added', 'evidence_linked', "
    "'corrective_action_created', 'corrective_action_status_changed', "
    "'corrective_action_completed', 'corrective_action_due_date_changed', "
    "'corrective_action_verification_recorded', 'corrective_action_assignment_changed', "
    "'finding_recorded', 'finding_review_recorded', 'finding_superseded', "
    "'emergency_contact_notified', 'emergency_action_recorded', 'emergency_evacuation_recorded', "
    "'investigation_concluded', 'closure_review_recorded', 'reopened', 'resolved', 'closed'"
)
def upgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint("ck_safety_incident_event_type", "safety_incident_events", f"event_type IN ({EVENT_TYPES})")
def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint("ck_safety_incident_event_type", "safety_incident_events", "event_type IN (" + EVENT_TYPES.replace("'emergency_evacuation_recorded', ", "") + ")")
