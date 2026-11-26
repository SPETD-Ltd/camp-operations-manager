"""add rain hours to attendance work entries

Revision ID: a1f16b716f45
Revises: b311fe9aca6c
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1f16b716f45"
down_revision: Union[str, Sequence[str], None] = "b311fe9aca6c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "attendance_work_entries",
        sa.Column(
            "rain_hours",
            sa.Numeric(precision=6, scale=2),
            server_default="0",
            nullable=False,
        ),
    )
    op.add_column(
        "attendance_work_entries",
        sa.Column(
            "rain_rate_snapshot",
            sa.Numeric(precision=12, scale=2),
            nullable=True,
        ),
    )

    op.drop_constraint(
        "ck_attendance_work_entry_hours",
        "attendance_work_entries",
        type_="check",
    )

    op.create_check_constraint(
        "ck_attendance_work_entry_hours",
        "attendance_work_entries",
        "ordinary_hours >= 0 AND rain_hours >= 0 "
        "AND ordinary_hours + rain_hours > 0 "
        "AND ordinary_hours + rain_hours <= 24",
    )

    op.create_check_constraint(
        "ck_attendance_work_entry_rain_snapshot",
        "attendance_work_entries",
        "(rain_hours = 0 AND rain_rate_snapshot IS NULL) OR "
        "(rain_hours > 0 AND rain_rate_snapshot IS NOT NULL "
        "AND rain_rate_snapshot >= 0)",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_attendance_work_entry_rain_snapshot",
        "attendance_work_entries",
        type_="check",
    )
    op.drop_constraint(
        "ck_attendance_work_entry_hours",
        "attendance_work_entries",
        type_="check",
    )

    op.create_check_constraint(
        "ck_attendance_work_entry_hours",
        "attendance_work_entries",
        "ordinary_hours > 0 AND ordinary_hours <= 24",
    )

    op.drop_column("attendance_work_entries", "rain_rate_snapshot")
    op.drop_column("attendance_work_entries", "rain_hours")
