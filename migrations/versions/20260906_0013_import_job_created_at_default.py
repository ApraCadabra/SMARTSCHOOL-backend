"""Restore the import-job creation timestamp default.

Revision ID: 20260906_0013
Revises: 20260831_0012
Create Date: 2026-09-06
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20260906_0013"
down_revision: str | None = "20260831_0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE import_jobs "
        "ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE import_jobs ALTER COLUMN created_at DROP DEFAULT")
