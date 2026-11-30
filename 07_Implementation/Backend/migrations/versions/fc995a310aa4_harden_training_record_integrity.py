"""harden training record integrity

Revision ID: fc995a310aa4
Revises: 95f9dfeaf5c1
Create Date: 2026-11-30 08:50:56.676166

"""
from typing import Sequence, Union

from alembic import op


revision: str = "fc995a310aa4"
down_revision: Union[str, Sequence[str], None] = "95f9dfeaf5c1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_training_programme_external_provider",
        "training_programmes",
        "provider_type = 'internal' OR (provider_name IS NOT NULL AND length(trim(provider_name)) > 0)",
    )
    op.create_check_constraint(
        "ck_training_participation_outcome",
        "training_participations",
        "participation_status NOT IN ('completed', 'unsuccessful') OR "
        "(training_outcome IS NOT NULL AND length(trim(training_outcome)) > 0)",
    )
    op.create_check_constraint(
        "ck_supervised_work_programme_participation_pair",
        "supervised_work_records",
        "(programme_id IS NULL AND participation_id IS NULL) OR "
        "(programme_id IS NOT NULL AND participation_id IS NOT NULL)",
    )
    op.create_check_constraint(
        "ck_supervised_work_task_project_pair",
        "supervised_work_records",
        "task_id IS NULL OR project_id IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_supervised_work_task_project_pair",
        "supervised_work_records",
        type_="check",
    )
    op.drop_constraint(
        "ck_supervised_work_programme_participation_pair",
        "supervised_work_records",
        type_="check",
    )
    op.drop_constraint(
        "ck_training_participation_outcome",
        "training_participations",
        type_="check",
    )
    op.drop_constraint(
        "ck_training_programme_external_provider",
        "training_programmes",
        type_="check",
    )
