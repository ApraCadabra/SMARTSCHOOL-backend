"""Add persisted legacy student import jobs.

Revision ID: 20260825_0009
Revises: 20260825_0008
Create Date: 2026-08-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260825_0009"
down_revision: str | None = "20260825_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "import_jobs",
        sa.Column("job_id", sa.String(length=36), nullable=False),
        sa.Column("academic_year_id", BIGINT, nullable=False),
        sa.Column("submitted_by_id", BIGINT, nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("rows", sa.JSON(), nullable=False),
        sa.Column("summary", sa.JSON(), nullable=True),
        sa.Column("errors", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_years.academic_year_id"],
            name="fk_import_jobs_academic_year_id_academic_years",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["submitted_by_id"],
            ["users.user_id"],
            name="fk_import_jobs_submitted_by_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("job_id", name="pk_import_jobs"),
    )
    op.create_index("ix_import_jobs_academic_year_id", "import_jobs", ["academic_year_id"])
    op.create_index("ix_import_jobs_submitted_by_id", "import_jobs", ["submitted_by_id"])
    op.create_index("ix_import_jobs_status", "import_jobs", ["status"])


def downgrade() -> None:
    op.drop_index("ix_import_jobs_status", table_name="import_jobs")
    op.drop_index("ix_import_jobs_submitted_by_id", table_name="import_jobs")
    op.drop_index("ix_import_jobs_academic_year_id", table_name="import_jobs")
    op.drop_table("import_jobs")
