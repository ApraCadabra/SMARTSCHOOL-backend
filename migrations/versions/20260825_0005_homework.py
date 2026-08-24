"""Add homework and eager student homework completion rows.

Revision ID: 20260825_0005
Revises: 20260824_0004
Create Date: 2026-08-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260825_0005"
down_revision: str | None = "20260824_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "homework",
        sa.Column("homework_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("class_subject_id", BIGINT, nullable=False),
        sa.Column("details", sa.String(), nullable=False),
        sa.Column("semester", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", BIGINT, nullable=True),
        sa.CheckConstraint("semester IN (1, 2)", name="semester"),
        sa.ForeignKeyConstraint(
            ["class_subject_id"],
            ["class_subjects.class_subject_id"],
            name="fk_homework_class_subject_id_class_subjects",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["deleted_by"],
            ["users.user_id"],
            name="fk_homework_deleted_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("homework_id", name="pk_homework"),
    )
    op.create_index("ix_homework_class_subject_id", "homework", ["class_subject_id"], unique=False)
    op.create_index("ix_homework_date", "homework", ["date"], unique=False)
    op.create_table(
        "student_homeworks",
        sa.Column("homework_id", BIGINT, nullable=False),
        sa.Column("student_id", BIGINT, nullable=False),
        sa.Column("is_completed", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.ForeignKeyConstraint(
            ["homework_id"],
            ["homework.homework_id"],
            name="fk_student_homeworks_homework_id_homework",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.student_id"],
            name="fk_student_homeworks_student_id_students",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("homework_id", "student_id", name="pk_student_homeworks"),
    )


def downgrade() -> None:
    op.drop_table("student_homeworks")
    op.drop_index("ix_homework_date", table_name="homework")
    op.drop_index("ix_homework_class_subject_id", table_name="homework")
    op.drop_table("homework")
