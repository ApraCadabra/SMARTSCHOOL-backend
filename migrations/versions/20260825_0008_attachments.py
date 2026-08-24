"""Add protected polymorphic attachment metadata.

Revision ID: 20260825_0008
Revises: 20260825_0007
Create Date: 2026-08-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260825_0008"
down_revision: str | None = "20260825_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "attachments",
        sa.Column("attachment_id", BIGINT, autoincrement=True, nullable=False),
        sa.Column("table_name", sa.String(length=100), nullable=False),
        sa.Column("foreign_key_id", BIGINT, nullable=False),
        sa.Column("path", sa.String(length=255), nullable=False),
        sa.Column("original_name", sa.String(length=255), nullable=False),
        sa.Column("stored_name", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("size", BIGINT, nullable=False),
        sa.Column("user_id", BIGINT, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.user_id"], name="fk_attachments_user_id_users", ondelete="RESTRICT"
        ),
        sa.CheckConstraint("size >= 0", name="size"),
        sa.PrimaryKeyConstraint("attachment_id", name="pk_attachments"),
        sa.UniqueConstraint("stored_name", name="uq_attachments_stored_name"),
    )
    op.create_index("ix_attachments_table_name", "attachments", ["table_name"], unique=False)
    op.create_index(
        "ix_attachments_foreign_key_id", "attachments", ["foreign_key_id"], unique=False
    )
    op.create_index("ix_attachments_user_id", "attachments", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_attachments_user_id", table_name="attachments")
    op.drop_index("ix_attachments_foreign_key_id", table_name="attachments")
    op.drop_index("ix_attachments_table_name", table_name="attachments")
    op.drop_table("attachments")
