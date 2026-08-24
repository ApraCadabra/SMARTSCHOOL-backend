"""Add grade definitions, student grades, and exams.

Revision ID: 20260825_0006
Revises: 20260825_0005
Create Date: 2026-08-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260825_0006"
down_revision: str | None = "20260825_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "grades",
        sa.Column("grade_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("subject_id", BIGINT, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("value", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.CheckConstraint("value > 0", name="value"),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.subject_id"],
            name="fk_grades_subject_id_subjects",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["deleted_by"],
            ["users.user_id"],
            name="fk_grades_deleted_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("grade_id", name="pk_grades"),
    )
    op.create_index("ix_grades_subject_id", "grades", ["subject_id"], unique=False)
    op.create_index(
        "uq_grades_active_subject_name",
        "grades",
        ["subject_id", "name"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
        sqlite_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "student_grades",
        sa.Column("student_grade_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("grade_id", BIGINT, nullable=False),
        sa.Column("student_id", BIGINT, nullable=False),
        sa.Column("value", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("academic_year_id", BIGINT, nullable=False),
        sa.Column("semester", sa.Integer(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.CheckConstraint("value >= 0", name="value"),
        sa.CheckConstraint("semester IN (1, 2)", name="semester"),
        sa.ForeignKeyConstraint(
            ["grade_id"],
            ["grades.grade_id"],
            name="fk_student_grades_grade_id_grades",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.student_id"],
            name="fk_student_grades_student_id_students",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_years.academic_year_id"],
            name="fk_student_grades_academic_year_id_academic_years",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["deleted_by"],
            ["users.user_id"],
            name="fk_student_grades_deleted_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("student_grade_id", name="pk_student_grades"),
    )
    op.create_index("ix_student_grades_grade_id", "student_grades", ["grade_id"], unique=False)
    op.create_index("ix_student_grades_student_id", "student_grades", ["student_id"], unique=False)
    op.create_index(
        "ix_student_grades_academic_year_id", "student_grades", ["academic_year_id"], unique=False
    )
    op.create_index(
        "uq_student_grades_active_identity",
        "student_grades",
        ["grade_id", "student_id", "academic_year_id", "semester"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
        sqlite_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "exams",
        sa.Column("exam_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("grade_id", BIGINT, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("semester", sa.Integer(), nullable=False),
        sa.Column("academic_year_id", BIGINT, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.CheckConstraint("semester IN (1, 2)", name="semester"),
        sa.ForeignKeyConstraint(
            ["grade_id"], ["grades.grade_id"], name="fk_exams_grade_id_grades", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_years.academic_year_id"],
            name="fk_exams_academic_year_id_academic_years",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["deleted_by"], ["users.user_id"], name="fk_exams_deleted_by_users", ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("exam_id", name="pk_exams"),
    )
    op.create_index("ix_exams_grade_id", "exams", ["grade_id"], unique=False)
    op.create_index("ix_exams_date", "exams", ["date"], unique=False)
    op.create_index("ix_exams_academic_year_id", "exams", ["academic_year_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_exams_academic_year_id", table_name="exams")
    op.drop_index("ix_exams_date", table_name="exams")
    op.drop_index("ix_exams_grade_id", table_name="exams")
    op.drop_table("exams")
    op.drop_index("uq_student_grades_active_identity", table_name="student_grades")
    op.drop_index("ix_student_grades_academic_year_id", table_name="student_grades")
    op.drop_index("ix_student_grades_student_id", table_name="student_grades")
    op.drop_index("ix_student_grades_grade_id", table_name="student_grades")
    op.drop_table("student_grades")
    op.drop_index("uq_grades_active_subject_name", table_name="grades")
    op.drop_index("ix_grades_subject_id", table_name="grades")
    op.drop_table("grades")
