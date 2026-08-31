"""Add a display color to each role.

Revision ID: 20260831_0011
Revises: 20260830_0010
Create Date: 2026-08-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260831_0011"
down_revision: str | None = "20260830_0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_ROLE_COLOR = "#2E7D32"


def upgrade() -> None:
    op.add_column(
        "roles",
        sa.Column(
            "color",
            sa.String(length=7),
            nullable=False,
            server_default=DEFAULT_ROLE_COLOR,
        ),
    )


def downgrade() -> None:
    op.drop_column("roles", "color")
