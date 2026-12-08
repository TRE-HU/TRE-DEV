"""access_request_download_requested

Revision ID: 0004_dar_download_requested
Revises: 0003_answer_translations
Create Date: 2026-12-08 01:30:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_dar_download_requested"
down_revision: Union[str, None] = "0003_answer_translations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "access_requests",
        sa.Column("download_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("access_requests", "download_requested")
