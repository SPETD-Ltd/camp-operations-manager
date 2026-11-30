"""Rename completion-report verification fields to neutral decision fields.

Revision ID: ded518f427c5
Revises: db31fd3f37bb
Create Date: 2026-11-29
"""
from typing import Sequence, Union

from alembic import op


revision: str = "ded518f427c5"
down_revision: Union[str, Sequence[str], None] = "db31fd3f37bb"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_operational_task_completion_report_verification",
        "operational_task_completion_reports",
        type_="check",
    )
    op.drop_constraint(
        "fk_operational_task_completion_report_verifier",
        "operational_task_completion_reports",
        type_="foreignkey",
    )
    op.alter_column(
        "operational_task_completion_reports",
        "verified_by_user_id",
        new_column_name="decision_by_user_id",
    )
    op.alter_column(
        "operational_task_completion_reports",
        "verified_at",
        new_column_name="decision_at",
    )
    op.alter_column(
        "operational_task_completion_reports",
        "verification_reason",
        new_column_name="decision_reason",
    )
    op.create_foreign_key(
        "fk_operational_task_completion_report_decider",
        "operational_task_completion_reports",
        "company_memberships",
        ["decision_by_user_id", "company_id"],
        ["user_id", "company_id"],
    )
    op.create_check_constraint(
        "ck_operational_task_completion_report_verification",
        "operational_task_completion_reports",
        "(status = 'pending_verification' AND verification_required IS TRUE "
        "AND decision_at IS NULL AND decision_by_user_id IS NULL AND decision_reason IS NULL) OR "
        "(status IN ('verified', 'returned') AND verification_required IS TRUE "
        "AND decision_at IS NOT NULL AND decision_by_user_id IS NOT NULL "
        "AND decision_reason IS NOT NULL) OR "
        "(status = 'not_required' AND verification_required IS FALSE "
        "AND decision_at IS NULL AND decision_by_user_id IS NULL AND decision_reason IS NULL)",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_operational_task_completion_report_verification",
        "operational_task_completion_reports",
        type_="check",
    )
    op.drop_constraint(
        "fk_operational_task_completion_report_decider",
        "operational_task_completion_reports",
        type_="foreignkey",
    )
    op.alter_column(
        "operational_task_completion_reports",
        "decision_by_user_id",
        new_column_name="verified_by_user_id",
    )
    op.alter_column(
        "operational_task_completion_reports",
        "decision_at",
        new_column_name="verified_at",
    )
    op.alter_column(
        "operational_task_completion_reports",
        "decision_reason",
        new_column_name="verification_reason",
    )
    op.create_foreign_key(
        "fk_operational_task_completion_report_verifier",
        "operational_task_completion_reports",
        "company_memberships",
        ["verified_by_user_id", "company_id"],
        ["user_id", "company_id"],
    )
    op.create_check_constraint(
        "ck_operational_task_completion_report_verification",
        "operational_task_completion_reports",
        "(status = 'pending_verification' AND verification_required IS TRUE "
        "AND verified_at IS NULL AND verified_by_user_id IS NULL AND verification_reason IS NULL) OR "
        "(status IN ('verified', 'returned') AND verification_required IS TRUE "
        "AND verified_at IS NOT NULL AND verified_by_user_id IS NOT NULL "
        "AND verification_reason IS NOT NULL) OR "
        "(status = 'not_required' AND verification_required IS FALSE "
        "AND verified_at IS NULL AND verified_by_user_id IS NULL AND verification_reason IS NULL)",
    )
