"""answer_translations

Revision ID: 0003_answer_translations
Revises: 0002_accounts_profile
Create Date: 2026-12-04 14:40:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_answer_translations"
down_revision: Union[str, None] = "0002_accounts_profile"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "datasets",
        sa.Column("answer_translations_json", sa.Text(), nullable=False, server_default="[]"),
    )


def downgrade() -> None:
    op.drop_column("datasets", "answer_translations_json")
