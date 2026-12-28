
"""make coverage verification timestamp nullable

Revision ID: 840a39a53960
Revises: 7dd008af9f7b
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "840a39a53960"
down_revision: Union[str, Sequence[str], None] = "7dd008af9f7b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Allow declared coverage records to have no verification timestamp.
    op.alter_column(
        "source_coverage",
        "verified_at",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        nullable=True,
    )

    # Previous timestamps were assigned at declaration time, not verification.
    # Clear them for records that have not actually been verified.
    op.execute(
        """
        UPDATE source_coverage
        SET verified_at = NULL
        WHERE verification_status != 'VERIFIED'
        """
    )


def downgrade() -> None:
    # Backfill timestamps before restoring NOT NULL.
    # created_at is used only to satisfy the old schema.
    op.execute(
        """
        UPDATE source_coverage
        SET verified_at = created_at
        WHERE verified_at IS NULL
        """
    )

    op.alter_column(
        "source_coverage",
        "verified_at",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        nullable=False,
    )
