"""Merge all accumulated backend migration heads and reconcile safety event types.

Revision ID: e9b4c2d7a610
Revises: f4b8d2a6c910, b2d7e4a91c60, c4e8a1d7b291, 7e2c9a4b1d60,
         d9e4a7c2f610, 9c3e7a1b5d20, c7e4a9d2f610, c4e8b1d6a920
"""

from typing import Sequence, Union

from alembic import op


revision: str = "e9b4c2d7a610"
down_revision: Union[str, Sequence[str], None] = (
    "f4b8d2a6c910",
    "b2d7e4a91c60",
    "c4e8a1d7b291",
    "7e2c9a4b1d60",
    "d9e4a7c2f610",
    "9c3e7a1b5d20",
    "c7e4a9d2f610",
    "c4e8b1d6a920",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

EVENT_TYPES = (
    "'reported', 'acknowledged', 'investigation_started', 'status_changed', "
    "'assignment_changed', 'note_added', 'evidence_linked', "
    "'corrective_action_created', 'corrective_action_status_changed', "
    "'corrective_action_completed', 'corrective_action_due_date_changed', "
    "'corrective_action_verification_recorded', 'corrective_action_assignment_changed', "
    "'corrective_action_progress_recorded', 'finding_recorded', "
    "'finding_review_recorded', 'finding_superseded', "
    "'emergency_contact_notified', 'emergency_action_recorded', "
    "'emergency_evacuation_recorded', 'investigation_concluded', "
    "'closure_review_recorded', 'reopened', 'resolved', 'closed'"
)


def upgrade() -> None:
    op.drop_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        type_="check",
    )
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        f"event_type IN ({EVENT_TYPES})",
    )


def downgrade() -> None:
    # The seven parent lineages carried incompatible versions of this CHECK.
    # Keep the complete safe union when returning to the pre-merge graph.
    op.drop_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        type_="check",
    )
    op.create_check_constraint(
        "ck_safety_incident_event_type",
        "safety_incident_events",
        f"event_type IN ({EVENT_TYPES})",
    )
