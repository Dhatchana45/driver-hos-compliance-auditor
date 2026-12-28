
"""add driver user role

Revision ID: 5102aa6084fb
Revises: d6f394600657
"""

from typing import Sequence, Union

from alembic import op


revision: str = "5102aa6084fb"
down_revision: Union[str, Sequence[str], None] = "d6f394600657"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_users_valid_role",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_valid_role",
        "users",
        "role IN ('ADMIN', 'COMPLIANCE_MANAGER', 'AUDITOR', 'VIEWER', 'DRIVER')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_users_valid_role",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_valid_role",
        "users",
        "role IN ('ADMIN', 'COMPLIANCE_MANAGER', 'AUDITOR', 'VIEWER')",
    )
