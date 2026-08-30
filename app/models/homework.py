"""Homework and per-student completion persistence models."""

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.people import Student
    from app.models.teaching import ClassSubject

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class Homework(Base):
    __tablename__ = "homework"
    __table_args__ = (CheckConstraint("semester IN (1, 2)", name="semester"),)

    homework_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    class_subject_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("class_subjects.class_subject_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    details: Mapped[str] = mapped_column(String, nullable=False)
    semester: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    class_subject: Mapped["ClassSubject"] = relationship(
        back_populates="homeworks", lazy="selectin"
    )
    student_homeworks: Mapped[list["StudentHomework"]] = relationship(back_populates="homework")


class StudentHomework(Base):
    __tablename__ = "student_homeworks"
    __table_args__ = (
        UniqueConstraint(
            "homework_id",
            "student_id",
            name="uq_student_homeworks_homework_student",
        ),
    )

    student_homework_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)

    homework_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("homework.homework_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("students.student_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    is_completed: Mapped[bool] = mapped_column(
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    homework: Mapped[Homework] = relationship(back_populates="student_homeworks", lazy="selectin")
    student: Mapped["Student"] = relationship(
        back_populates="homework_assignments", lazy="selectin"
    )
