"""Persistent, user-owned in-app notifications."""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import NotificationType
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class Notification(Base):
    """A notification visible to exactly one recipient user."""

    __tablename__ = "notifications"

    notification_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    recipient_user_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    type: Mapped[NotificationType] = mapped_column(String(64), nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    resource_type: Mapped[str | None] = mapped_column(String(64), index=True)
    resource_id: Mapped[int | None] = mapped_column(BIGINT, index=True)
    destination: Mapped[str | None] = mapped_column(String(250))
    idempotency_key: Mapped[str | None] = mapped_column(String(255))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )

    recipient: Mapped["User"] = relationship(back_populates="notifications", lazy="selectin")


Index("ix_notifications_recipient_created", Notification.recipient_user_id, Notification.created_at)
Index(
    "uq_notifications_recipient_idempotency",
    Notification.recipient_user_id,
    Notification.idempotency_key,
    unique=True,
    postgresql_where=Notification.idempotency_key.is_not(None),
    sqlite_where=text("idempotency_key IS NOT NULL"),
)
