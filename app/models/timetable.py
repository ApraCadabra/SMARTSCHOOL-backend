"""Current timetable persistence model."""

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Index, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.teaching import ClassSubject, Session

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class Timetable(Base):
    """One current assignment of a class subject to a weekly session slot."""

    __tablename__ = "timetables"
    __table_args__ = (
        UniqueConstraint(
            "session_id", "class_subject_id", name="uq_timetables_session_class_subject"
        ),
    )

    timetable_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("sessions.session_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    class_subject_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("class_subjects.class_subject_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    session: Mapped["Session"] = relationship(back_populates="timetable_entries", lazy="selectin")
    class_subject: Mapped["ClassSubject"] = relationship(
        back_populates="timetable_entries", lazy="selectin"
    )


Index("ix_timetables_session_class_subject", Timetable.session_id, Timetable.class_subject_id)
