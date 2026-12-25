"""Support controlled reopening and repeat investigation conclusions and closure reviews for safety incidents.

Revision ID: c4e8a1d7b291
Revises: b8d3e6f1a920
"""
from typing import Sequence, Union

from alembic import op


revision: str = "c4e8a1d7b291"
down_revision: Union[str, Sequence[str], None] = "b8d3e6f1a920"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "uq_safety_incident_closure_review_once",
        "safety_incident_closure_reviews",
        type_="unique",
    )
    op.drop_constraint(
        "uq_safety_incident_conclusion_once",
        "safety_incident_investigation_conclusions",
        type_="unique",
    )
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'corrective_action_due_date_changed', 'corrective_action_verification_recorded', 'corrective_action_assignment_changed', 'corrective_action_progress_recorded', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'investigation_concluded', 'closure_review_recorded', 'reopened', 'resolved', 'closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'corrective_action_due_date_changed', 'corrective_action_verification_recorded', 'corrective_action_assignment_changed', 'corrective_action_progress_recorded', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'investigation_concluded', 'closure_review_recorded', 'resolved', 'closed')",
    )
    op.create_unique_constraint(
        "uq_safety_incident_closure_review_once",
        "safety_incident_closure_reviews",
        ["incident_id"],
    )
    op.create_unique_constraint(
        "uq_safety_incident_conclusion_once",
        "safety_incident_investigation_conclusions",
        ["incident_id"],
    )
