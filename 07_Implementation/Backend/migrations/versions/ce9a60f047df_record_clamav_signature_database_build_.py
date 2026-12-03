"""record ClamAV signature database build timestamp

Revision ID: ce9a60f047df
Revises: 48ffe5c922a0
Create Date: 2026-12-03 19:19:17.402228

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'ce9a60f047df'
down_revision: Union[str, Sequence[str], None] = '48ffe5c922a0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'document_scan_attempts',
        sa.Column('signature_database_built_at', sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('document_scan_attempts', 'signature_database_built_at')
