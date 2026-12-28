
"""add carrier master and driver relationship

Revision ID: bafefdb96b4b
Revises: f28a0c80339b
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "bafefdb96b4b"
down_revision: Union[str, Sequence[str], None] = "f28a0c80339b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "drivers",
        sa.Column("carrier_id", sa.Integer(), nullable=True),
    )

    op.create_index(
        "ix_drivers_carrier_id",
        "drivers",
        ["carrier_id"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_drivers_carrier_id_carriers",
        "drivers",
        "carriers",
        ["carrier_id"],
        ["id"],
    )

    connection = op.get_bind()

    driver_carriers = connection.execute(
        sa.text(
            """
            SELECT DISTINCT TRIM(carrier_name) AS carrier_name
            FROM drivers
            WHERE carrier_name IS NOT NULL
              AND TRIM(carrier_name) <> ''
            ORDER BY TRIM(carrier_name)
            """
        )
    ).fetchall()

    for index, row in enumerate(driver_carriers, start=1):
        carrier_name = row.carrier_name
        carrier_code = f"CAR-{index:04d}"

        carrier_id = connection.execute(
            sa.text(
                """
                INSERT INTO carriers (
                    carrier_code,
                    carrier_name,
                    is_active,
                    created_at
                )
                VALUES (
                    :carrier_code,
                    :carrier_name,
                    TRUE,
                    NOW()
                )
                RETURNING id
                """
            ),
            {
                "carrier_code": carrier_code,
                "carrier_name": carrier_name,
            },
        ).scalar_one()

        connection.execute(
            sa.text(
                """
                UPDATE drivers
                SET carrier_id = :carrier_id
                WHERE TRIM(carrier_name) = :carrier_name
                """
            ),
            {
                "carrier_id": carrier_id,
                "carrier_name": carrier_name,
            },
        )


def downgrade() -> None:
    op.drop_constraint(
        "fk_drivers_carrier_id_carriers",
        "drivers",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_drivers_carrier_id",
        table_name="drivers",
    )

    op.drop_column("drivers", "carrier_id")
