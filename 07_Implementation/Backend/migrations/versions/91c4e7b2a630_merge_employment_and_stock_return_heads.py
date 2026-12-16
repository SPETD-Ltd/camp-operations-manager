"""Merge employment lifecycle and stock-return integrity migration heads.

Revision ID: 91c4e7b2a630
Revises: 5a7c9e2d1f40, f8a4c1d7e203
"""

from typing import Sequence, Union

revision: str = "91c4e7b2a630"
down_revision: Union[str, Sequence[str], None] = (
    "5a7c9e2d1f40",
    "f8a4c1d7e203",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
