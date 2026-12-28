
"""add coverage verification status

Revision ID: 7dd008af9f7b
Revises: 523b9959e218
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7dd008af9f7b"
down_revision: Union[str, Sequence[str], None] = "523b9959e218"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Existing records receive DECLARED automatically.
    op.add_column(
        "source_coverage",
        sa.Column(
            "verification_status",
            sa.String(length=20),
            nullable=False,
            server_default="DECLARED",
        ),
    )

    # Restrict verification status to supported values.
    op.create_check_constraint(
        "ck_source_coverage_verification_status",
        "source_coverage",
        "verification_status IN ('DECLARED', 'VERIFIED', 'REJECTED')",
    )

    # Keep the default in the application model rather than permanently
    # imposing a database default on future inserts.
    op.alter_column(
        "source_coverage",
        "verification_status",
        server_default=None,
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_source_coverage_verification_status",
        "source_coverage",
        type_="check",
    )

    op.drop_column(
        "source_coverage",
        "verification_status",
    )
