"""Add subjects, teaching assignments, scheduling slots, and availability.

Revision ID: 20260824_0003
Revises: 20260824_0002
Create Date: 2026-08-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260824_0003"
down_revision: str | None = "20260824_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "subjects",
        sa.Column("subject_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("grade_level", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("total_grade", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("number_of_sessions", sa.Integer(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.CheckConstraint("grade_level > 0", name="grade_level"),
        sa.CheckConstraint("total_grade > 0", name="total_grade"),
        sa.CheckConstraint("number_of_sessions > 0", name="number_of_sessions"),
        sa.ForeignKeyConstraint(
            ["deleted_by"],
            ["users.user_id"],
            name="fk_subjects_deleted_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("subject_id", name="pk_subjects"),
    )
    op.create_index(
        "uq_subjects_active_grade_level_name",
        "subjects",
        ["grade_level", "name"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
        sqlite_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "class_subjects",
        sa.Column("class_subject_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("class_id", BIGINT, nullable=False),
        sa.Column("subject_id", BIGINT, nullable=False),
        sa.Column("teacher_id", BIGINT, nullable=False),
        sa.ForeignKeyConstraint(
            ["class_id"],
            ["classes.class_id"],
            name="fk_class_subjects_class_id_classes",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.subject_id"],
            name="fk_class_subjects_subject_id_subjects",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"],
            ["teachers.teacher_id"],
            name="fk_class_subjects_teacher_id_teachers",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("class_subject_id", name="pk_class_subjects"),
        sa.UniqueConstraint("class_id", "subject_id", name="uq_class_subjects_class_subject"),
    )
    op.create_index("ix_class_subjects_class_id", "class_subjects", ["class_id"], unique=False)
    op.create_index("ix_class_subjects_subject_id", "class_subjects", ["subject_id"], unique=False)
    op.create_index("ix_class_subjects_teacher_id", "class_subjects", ["teacher_id"], unique=False)
    op.create_table(
        "days",
        sa.Column("day_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("day", sa.String(length=9), nullable=False),
        sa.CheckConstraint(
            "day IN ('SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY')",
            name="weekday",
        ),
        sa.PrimaryKeyConstraint("day_id", name="pk_days"),
        sa.UniqueConstraint("day", name="uq_days_day"),
    )
    op.create_table(
        "sessions",
        sa.Column("session_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("day_id", BIGINT, nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.CheckConstraint("start_time < end_time", name="time_order"),
        sa.ForeignKeyConstraint(
            ["day_id"],
            ["days.day_id"],
            name="fk_sessions_day_id_days",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("session_id", name="pk_sessions"),
        sa.UniqueConstraint("day_id", "start_time", "end_time", name="uq_sessions_day_times"),
    )
    op.create_index("ix_sessions_day_id", "sessions", ["day_id"], unique=False)
    op.create_table(
        "teacher_availability",
        sa.Column("teacher_id", BIGINT, nullable=False),
        sa.Column("session_id", BIGINT, nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["sessions.session_id"],
            name="fk_teacher_availability_session_id_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"],
            ["teachers.teacher_id"],
            name="fk_teacher_availability_teacher_id_teachers",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("teacher_id", "session_id", name="pk_teacher_availability"),
    )


def downgrade() -> None:
    op.drop_table("teacher_availability")
    op.drop_index("ix_sessions_day_id", table_name="sessions")
    op.drop_table("sessions")
    op.drop_table("days")
    op.drop_index("ix_class_subjects_teacher_id", table_name="class_subjects")
    op.drop_index("ix_class_subjects_subject_id", table_name="class_subjects")
    op.drop_index("ix_class_subjects_class_id", table_name="class_subjects")
    op.drop_table("class_subjects")
    op.drop_index("uq_subjects_active_grade_level_name", table_name="subjects")
    op.drop_table("subjects")
