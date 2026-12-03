"""allow rescan generations to reconcile one destination

Revision ID: 5a3eb0a4edf5
Revises: a68f01a62144
Create Date: 2026-12-03 19:42:09.353479

"""
from typing import Sequence, Union

from alembic import op


revision: str = '5a3eb0a4edf5'
down_revision: Union[str, Sequence[str], None] = 'a68f01a62144'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        'uq_document_promotion_job_destination',
        'document_promotion_jobs',
        type_='unique',
    )


def downgrade() -> None:
    op.create_unique_constraint(
        'uq_document_promotion_job_destination',
        'document_promotion_jobs',
        ['company_id', 'destination_storage_key'],
    )
