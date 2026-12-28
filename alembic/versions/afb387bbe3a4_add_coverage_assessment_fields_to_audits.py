
"""add coverage assessment fields to audits

Revision ID: afb387bbe3a4
Revises: 840a39a53960
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "afb387bbe3a4"
down_revision: Union[str, Sequence[str], None] = "840a39a53960"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "audits",
        sa.Column(
            "coverage_status",
            sa.String(length=40),
            nullable=False,
            server_default="NOT_ASSESSED",
        ),
    )

    op.add_column(
        "audits",
        sa.Column(
            "coverage_verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.add_column(
        "audits",
        sa.Column(
            "history_complete",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    # Keep defaults for existing rows during migration only.
    op.alter_column(
        "audits",
        "coverage_status",
        server_default=None,
    )
    op.alter_column(
        "audits",
        "coverage_verified",
        server_default=None,
    )
    op.alter_column(
        "audits",
        "history_complete",
        server_default=None,
    )


def downgrade() -> None:
    op.drop_column("audits", "history_complete")
    op.drop_column("audits", "coverage_verified")
    op.drop_column("audits", "coverage_status")
