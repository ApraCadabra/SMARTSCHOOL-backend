"""Add current timetable entries.

Revision ID: 20260825_0007
Revises: 20260825_0006
Create Date: 2026-08-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260825_0007"
down_revision: str | None = "20260825_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "timetables",
        sa.Column("timetable_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("session_id", BIGINT, nullable=False),
        sa.Column("class_subject_id", BIGINT, nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["sessions.session_id"],
            name="fk_timetables_session_id_sessions",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["class_subject_id"],
            ["class_subjects.class_subject_id"],
            name="fk_timetables_class_subject_id_class_subjects",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("timetable_id", name="pk_timetables"),
        sa.UniqueConstraint(
            "session_id", "class_subject_id", name="uq_timetables_session_class_subject"
        ),
    )
    op.create_index("ix_timetables_session_id", "timetables", ["session_id"], unique=False)
    op.create_index(
        "ix_timetables_class_subject_id", "timetables", ["class_subject_id"], unique=False
    )
    op.create_index(
        "ix_timetables_session_class_subject",
        "timetables",
        ["session_id", "class_subject_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_timetables_session_class_subject", table_name="timetables")
    op.drop_index("ix_timetables_class_subject_id", table_name="timetables")
    op.drop_index("ix_timetables_session_id", table_name="timetables")
    op.drop_table("timetables")
