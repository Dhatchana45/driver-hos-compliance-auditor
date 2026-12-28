
"""add gps device location tracking

Revision ID: 0efc0ee4ca21
Revises: 9fcc9ea2576a
Create Date: 2026-12-28 12:34:28.561929
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0efc0ee4ca21"
down_revision: Union[str, Sequence[str], None] = "9fcc9ea2576a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "gps_device_locations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("gps_device_id", sa.Integer(), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("accuracy_meters", sa.Float(), nullable=True),
        sa.Column("speed_kmh", sa.Float(), nullable=True),
        sa.Column("heading", sa.Float(), nullable=True),
        sa.Column("network_type", sa.String(length=20), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),

        sa.CheckConstraint(
            "latitude >= -90 AND latitude <= 90",
            name="ck_gps_device_location_latitude",
        ),
        sa.CheckConstraint(
            "longitude >= -180 AND longitude <= 180",
            name="ck_gps_device_location_longitude",
        ),
        sa.CheckConstraint(
            "accuracy_meters IS NULL OR accuracy_meters >= 0",
            name="ck_gps_device_location_accuracy",
        ),
        sa.CheckConstraint(
            "speed_kmh IS NULL OR speed_kmh >= 0",
            name="ck_gps_device_location_speed",
        ),
        sa.CheckConstraint(
            "heading IS NULL OR (heading >= 0 AND heading < 360)",
            name="ck_gps_device_location_heading",
        ),

        sa.ForeignKeyConstraint(
            ["gps_device_id"],
            ["gps_devices.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_gps_device_locations_id",
        "gps_device_locations",
        ["id"],
        unique=False,
    )

    op.create_index(
        "ix_gps_device_locations_gps_device_id",
        "gps_device_locations",
        ["gps_device_id"],
        unique=False,
    )

    op.create_index(
        "ix_gps_device_locations_device_recorded",
        "gps_device_locations",
        ["gps_device_id", "recorded_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_gps_device_locations_device_recorded",
        table_name="gps_device_locations",
    )
    op.drop_index(
        "ix_gps_device_locations_gps_device_id",
        table_name="gps_device_locations",
    )
    op.drop_index(
        "ix_gps_device_locations_id",
        table_name="gps_device_locations",
    )
    op.drop_table("gps_device_locations")
