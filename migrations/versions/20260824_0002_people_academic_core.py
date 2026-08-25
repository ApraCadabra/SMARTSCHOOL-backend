"""Add people and academic-core tables.

Revision ID: 20260824_0002
Revises: 20260824_0001
Create Date: 2026-08-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260824_0002"
down_revision: str | None = "20260824_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
GENDER = sa.Enum(
    "MALE",
    "FEMALE",
    name="student_gender",
    native_enum=False,
    create_constraint=False,
)


def upgrade() -> None:
    op.create_table(
        "academic_years",
        sa.Column("academic_year_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=20), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.CheckConstraint("start_date < end_date", name="ck_academic_year_dates"),
        sa.PrimaryKeyConstraint("academic_year_id", name="pk_academic_years"),
        sa.UniqueConstraint("name", name="uq_academic_years_name"),
        sa.UniqueConstraint("start_date", "end_date", name="uq_academic_years_dates"),
    )
    op.create_table(
        "teachers",
        sa.Column("teacher_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("user_id", BIGINT, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.ForeignKeyConstraint(
            ["deleted_by"],
            ["users.user_id"],
            name="fk_teachers_deleted_by_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_teachers_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("teacher_id", name="pk_teachers"),
    )
    op.create_index("ix_teachers_user_id", "teachers", ["user_id"], unique=True)
    op.create_table(
        "guardians",
        sa.Column("guardian_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("user_id", BIGINT, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.ForeignKeyConstraint(
            ["deleted_by"],
            ["users.user_id"],
            name="fk_guardians_deleted_by_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_guardians_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("guardian_id", name="pk_guardians"),
    )
    op.create_index("ix_guardians_user_id", "guardians", ["user_id"], unique=True)
    op.create_table(
        "students",
        sa.Column("student_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("guardian_id", BIGINT, nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("address", sa.String(), nullable=True),
        sa.Column("gender", GENDER, nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=False),
        sa.Column("is_verified", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.CheckConstraint("gender IN ('MALE', 'FEMALE')", name="student_gender"),
        sa.ForeignKeyConstraint(
            ["deleted_by"],
            ["users.user_id"],
            name="fk_students_deleted_by_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["guardian_id"],
            ["guardians.guardian_id"],
            name="fk_students_guardian_id_guardians",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("student_id", name="pk_students"),
    )
    op.create_index("ix_students_guardian_id", "students", ["guardian_id"], unique=False)
    op.create_table(
        "classes",
        sa.Column("class_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("academic_year_id", BIGINT, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("grade_level", sa.Integer(), nullable=False),
        sa.Column("supervisor_id", BIGINT, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.CheckConstraint("grade_level > 0", name="ck_classes_grade_level"),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_years.academic_year_id"],
            name="fk_classes_academic_year_id_academic_years",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["deleted_by"],
            ["users.user_id"],
            name="fk_classes_deleted_by_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["supervisor_id"],
            ["teachers.teacher_id"],
            name="fk_classes_supervisor_id_teachers",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("class_id", name="pk_classes"),
    )
    op.create_index("ix_classes_academic_year_id", "classes", ["academic_year_id"], unique=False)
    op.create_index("ix_classes_supervisor_id", "classes", ["supervisor_id"], unique=False)
    op.create_index(
        "uq_classes_active_academic_year_name",
        "classes",
        ["academic_year_id", "name"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
        sqlite_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "enrollments",
        sa.Column("enrollment_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("student_id", BIGINT, nullable=False),
        sa.Column("class_id", BIGINT, nullable=False),
        sa.ForeignKeyConstraint(
            ["class_id"],
            ["classes.class_id"],
            name="fk_enrollments_class_id_classes",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.student_id"],
            name="fk_enrollments_student_id_students",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("enrollment_id", name="pk_enrollments"),
        sa.UniqueConstraint("student_id", "class_id", name="uq_enrollments_student_class"),
    )
    op.create_index("ix_enrollments_class_id", "enrollments", ["class_id"], unique=False)
    op.create_index("ix_enrollments_student_id", "enrollments", ["student_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_enrollments_student_id", table_name="enrollments")
    op.drop_index("ix_enrollments_class_id", table_name="enrollments")
    op.drop_table("enrollments")
    op.drop_index("uq_classes_active_academic_year_name", table_name="classes")
    op.drop_index("ix_classes_supervisor_id", table_name="classes")
    op.drop_index("ix_classes_academic_year_id", table_name="classes")
    op.drop_table("classes")
    op.drop_index("ix_students_guardian_id", table_name="students")
    op.drop_table("students")
    op.drop_index("ix_guardians_user_id", table_name="guardians")
    op.drop_table("guardians")
    op.drop_index("ix_teachers_user_id", table_name="teachers")
    op.drop_table("teachers")
    op.drop_table("academic_years")
