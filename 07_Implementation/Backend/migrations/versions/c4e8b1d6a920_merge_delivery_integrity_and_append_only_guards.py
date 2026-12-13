"""Merge delivery-ledger integrity and append-only protection migrations.

Revision ID: c4e8b1d6a920
Revises: a61d9f3c7b20, 91c7e4a2b650
Create Date: 2026-12-13
"""

from typing import Sequence, Union


revision: str = "c4e8b1d6a920"
down_revision: Union[str, Sequence[str], None] = (
    "a61d9f3c7b20",
    "91c7e4a2b650",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Merge the two additive hardening branches."""


def downgrade() -> None:
    """No schema operation is associated with this merge revision."""
