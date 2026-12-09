"""access_request_approved_until

Revision ID: 0005_dar_approved_until
Revises: 0004_dar_download_requested
Create Date: 2026-12-08 22:30:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005_dar_approved_until"
down_revision: Union[str, None] = "0004_dar_download_requested"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("access_requests", sa.Column("approved_until", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("access_requests", "approved_until")
