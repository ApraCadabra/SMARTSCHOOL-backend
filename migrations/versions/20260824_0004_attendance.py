"""Add exception-only attendance records.

Revision ID: 20260824_0004
Revises: 20260824_0003
Create Date: 2026-08-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260824_0004"
down_revision: str | None = "20260824_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "attendance_exceptions",
        sa.Column("attendance_exception_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("student_id", BIGINT, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("arrival_time", sa.Time(), nullable=True),
        sa.Column("updated_by_id", BIGINT, nullable=False),
        sa.CheckConstraint(
            "status IN ('ABSENT', 'EXCUSED_ABSENCE', 'LATE')",
            name="status",
        ),
        sa.CheckConstraint(
            "status != 'LATE' OR arrival_time IS NOT NULL",
            name="late_arrival_time",
        ),
        sa.CheckConstraint(
            "status != 'EXCUSED_ABSENCE' OR (reason IS NOT NULL AND trim(reason) <> '')",
            name="excused_reason",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.student_id"],
            name="fk_attendance_exceptions_student_id_students",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.user_id"],
            name="fk_attendance_exceptions_updated_by_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("attendance_exception_id", name="pk_attendance_exceptions"),
        sa.UniqueConstraint("student_id", "date", name="uq_attendance_exceptions_student_date"),
    )
    op.create_index(
        "ix_attendance_exceptions_student_id",
        "attendance_exceptions",
        ["student_id"],
        unique=False,
    )
    op.create_index(
        "ix_attendance_exceptions_date",
        "attendance_exceptions",
        ["date"],
        unique=False,
    )
    op.create_index(
        "ix_attendance_exceptions_updated_by_id",
        "attendance_exceptions",
        ["updated_by_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_attendance_exceptions_updated_by_id", table_name="attendance_exceptions")
    op.drop_index("ix_attendance_exceptions_date", table_name="attendance_exceptions")
    op.drop_index("ix_attendance_exceptions_student_id", table_name="attendance_exceptions")
    op.drop_table("attendance_exceptions")
