"""Give student homework rows stable attachment target IDs.

Revision ID: 20260830_0010
Revises: 20260825_0009
Create Date: 2026-08-30
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260830_0010"
down_revision: str | None = "20260825_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    if op.get_bind().dialect.name == "sqlite":
        op.create_table(
            "student_homeworks_new",
            sa.Column("student_homework_id", BIGINT, autoincrement=True, nullable=False),
            sa.Column("homework_id", BIGINT, nullable=False),
            sa.Column("student_id", BIGINT, nullable=False),
            sa.Column(
                "is_completed",
                sa.Boolean(),
                server_default=sa.text("false"),
                nullable=False,
            ),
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
            sa.PrimaryKeyConstraint("student_homework_id", name="pk_student_homeworks"),
            sa.UniqueConstraint(
                "homework_id",
                "student_id",
                name="uq_student_homeworks_homework_student",
            ),
        )
        op.execute(
            "INSERT INTO student_homeworks_new "
            "(homework_id, student_id, is_completed) "
            "SELECT homework_id, student_id, is_completed FROM student_homeworks"
        )
        op.drop_table("student_homeworks")
        op.rename_table("student_homeworks_new", "student_homeworks")
    else:
        sequence = "student_homeworks_student_homework_id_seq"
        op.execute(sa.text(f"CREATE SEQUENCE {sequence}"))
        op.add_column(
            "student_homeworks",
            sa.Column(
                "student_homework_id",
                sa.BigInteger(),
                server_default=sa.text(f"nextval('{sequence}')"),
                nullable=False,
            ),
        )
        op.execute(
            sa.text(f"ALTER SEQUENCE {sequence} OWNED BY student_homeworks.student_homework_id")
        )
        op.drop_constraint("pk_student_homeworks", "student_homeworks", type_="primary")
        op.create_primary_key("pk_student_homeworks", "student_homeworks", ["student_homework_id"])
        op.create_unique_constraint(
            "uq_student_homeworks_homework_student",
            "student_homeworks",
            ["homework_id", "student_id"],
        )
    op.create_index("ix_student_homeworks_homework_id", "student_homeworks", ["homework_id"])
    op.create_index("ix_student_homeworks_student_id", "student_homeworks", ["student_id"])


def downgrade() -> None:
    op.drop_index("ix_student_homeworks_student_id", table_name="student_homeworks")
    op.drop_index("ix_student_homeworks_homework_id", table_name="student_homeworks")
    if op.get_bind().dialect.name == "sqlite":
        op.create_table(
            "student_homeworks_old",
            sa.Column("homework_id", BIGINT, nullable=False),
            sa.Column("student_id", BIGINT, nullable=False),
            sa.Column(
                "is_completed",
                sa.Boolean(),
                server_default=sa.text("false"),
                nullable=False,
            ),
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
        op.execute(
            "INSERT INTO student_homeworks_old "
            "(homework_id, student_id, is_completed) "
            "SELECT homework_id, student_id, is_completed FROM student_homeworks"
        )
        op.drop_table("student_homeworks")
        op.rename_table("student_homeworks_old", "student_homeworks")
    else:
        op.drop_constraint(
            "uq_student_homeworks_homework_student",
            "student_homeworks",
            type_="unique",
        )
        op.drop_constraint("pk_student_homeworks", "student_homeworks", type_="primary")
        op.create_primary_key(
            "pk_student_homeworks",
            "student_homeworks",
            ["homework_id", "student_id"],
        )
        op.drop_column("student_homeworks", "student_homework_id")
