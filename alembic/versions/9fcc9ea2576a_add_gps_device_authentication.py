
"""add gps device authentication

Revision ID: 9fcc9ea2576a
Revises: 7174f4f253c7
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9fcc9ea2576a"
down_revision: Union[str, Sequence[str], None] = "7174f4f253c7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "gps_devices",
        sa.Column("device_token_hash", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "gps_devices",
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_unique_constraint(
        "uq_gps_devices_device_token_hash",
        "gps_devices",
        ["device_token_hash"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_gps_devices_device_token_hash",
        "gps_devices",
        type_="unique",
    )
    op.drop_column("gps_devices", "last_seen_at")
    op.drop_column("gps_devices", "device_token_hash")
