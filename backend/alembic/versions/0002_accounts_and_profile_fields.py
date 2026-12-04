"""accounts_and_profile_fields

Revision ID: 0002_accounts_profile
Revises: 0001_initial_schema
Create Date: 2026-12-03 22:00:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_accounts_profile"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("organization", sa.String(length=200), nullable=False, server_default=""))
    op.add_column("users", sa.Column("department", sa.String(length=200), nullable=False, server_default=""))
    op.add_column("users", sa.Column("position", sa.String(length=200), nullable=False, server_default=""))
    op.add_column("users", sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("users", sa.Column("institution_verified", sa.Boolean(), nullable=False, server_default=sa.true()))

    op.create_table(
        "account_applications",
        sa.Column("application_id", sa.String(length=64), nullable=False),
        sa.Column("requested_role", sa.String(length=32), nullable=False),
        sa.Column("assigned_role", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("organization", sa.String(length=200), nullable=False),
        sa.Column("department", sa.String(length=200), nullable=False),
        sa.Column("position", sa.String(length=200), nullable=False),
        sa.Column("country", sa.String(length=120), nullable=False),
        sa.Column("affiliation", sa.Text(), nullable=False),
        sa.Column("interests", sa.Text(), nullable=True),
        sa.Column("orcid", sa.String(length=64), nullable=True),
        sa.Column("invitation_code_hash", sa.String(length=64), nullable=True),
        sa.Column("consent", sa.Boolean(), nullable=False),
        sa.Column("email_verified", sa.Boolean(), nullable=False),
        sa.Column("institution_verified", sa.Boolean(), nullable=False),
        sa.Column("verification_token_hash", sa.String(length=64), nullable=True),
        sa.Column("verification_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("reviewed_by", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.user_id"]),
        sa.PrimaryKeyConstraint("application_id"),
    )
    op.create_index(op.f("ix_account_applications_email"), "account_applications", ["email"], unique=False)
    op.create_index(op.f("ix_account_applications_status"), "account_applications", ["status"], unique=False)
    op.create_index(
        op.f("ix_account_applications_verification_token_hash"),
        "account_applications",
        ["verification_token_hash"],
        unique=True,
    )

    op.create_table(
        "account_invitations",
        sa.Column("invitation_id", sa.String(length=64), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("allowed_role", sa.String(length=32), nullable=False),
        sa.Column("organization", sa.String(length=200), nullable=False),
        sa.Column("is_used", sa.Boolean(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.user_id"]),
        sa.PrimaryKeyConstraint("invitation_id"),
    )
    op.create_index(op.f("ix_account_invitations_code_hash"), "account_invitations", ["code_hash"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_account_invitations_code_hash"), table_name="account_invitations")
    op.drop_table("account_invitations")
    op.drop_index(op.f("ix_account_applications_verification_token_hash"), table_name="account_applications")
    op.drop_index(op.f("ix_account_applications_status"), table_name="account_applications")
    op.drop_index(op.f("ix_account_applications_email"), table_name="account_applications")
    op.drop_table("account_applications")
    op.drop_column("users", "institution_verified")
    op.drop_column("users", "email_verified")
    op.drop_column("users", "position")
    op.drop_column("users", "department")
    op.drop_column("users", "organization")
