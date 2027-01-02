"""Reconcile accumulated Alembic heads and safety incident event types.

Revision ID: f6a9c2d8e4b1
Revises: f4b8d2a6c910, b2d7e4a91c60, c4e8a1d7b291, 7e2c9a4b1d60,
         d9e4a7c2f610, 9c3e7a1b5d20, c7e4a9d2f610

The seven accumulated lineages are joined here. The event constraint is rebuilt
after every parent has run so the final schema accepts the complete application
event vocabulary, regardless of which parallel lineage last recreated it.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "f6a9c2d8e4b1"
down_revision: Union[str, Sequence[str], None] = (
    "f4b8d2a6c910",
    "b2d7e4a91c60",
    "c4e8a1d7b291",
    "7e2c9a4b1d60",
    "d9e4a7c2f610",
    "9c3e7a1b5d20",
    "c7e4a9d2f610",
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
    # Keep the union constraint when returning to the pre-merge heads. It is a
    # safe superset for every parent lineage; narrowing it would reject valid
    # records written by the other parent lineage.
    pass
