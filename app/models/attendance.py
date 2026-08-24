"""Exception-only daily attendance persistence model."""

from datetime import date, time
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import AttendanceStatus
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.people import Student

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class AttendanceException(Base):
    __tablename__ = "attendance_exceptions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ABSENT', 'EXCUSED_ABSENCE', 'LATE')",
            name="status",
        ),
        CheckConstraint(
            "status != 'LATE' OR arrival_time IS NOT NULL",
            name="late_arrival_time",
        ),
        CheckConstraint(
            "status != 'EXCUSED_ABSENCE' OR (reason IS NOT NULL AND trim(reason) <> '')",
            name="excused_reason",
        ),
        UniqueConstraint("student_id", "date", name="uq_attendance_exceptions_student_date"),
    )

    attendance_exception_id: Mapped[int] = mapped_column(
        BIGINT, primary_key=True, autoincrement=True
    )
    student_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("students.student_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[AttendanceStatus] = mapped_column(String(20), nullable=False)
    reason: Mapped[str | None] = mapped_column(String)
    arrival_time: Mapped[time | None] = mapped_column(Time)
    updated_by_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    student: Mapped["Student"] = relationship(
        back_populates="attendance_exceptions", lazy="selectin"
    )
