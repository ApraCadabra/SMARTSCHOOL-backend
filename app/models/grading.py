"""Grade definitions, student grade results, and exam metadata models."""

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.people import Student
    from app.models.teaching import Subject

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class Grade(Base):
    __tablename__ = "grades"
    __table_args__ = (CheckConstraint("value > 0", name="value"),)

    grade_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    subject_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("subjects.subject_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    subject: Mapped["Subject"] = relationship(back_populates="grades", lazy="selectin")
    student_grades: Mapped[list["StudentGrade"]] = relationship(back_populates="grade")
    exams: Mapped[list["Exam"]] = relationship(back_populates="grade")


Index(
    "uq_grades_active_subject_name",
    Grade.subject_id,
    Grade.name,
    unique=True,
    postgresql_where=Grade.deleted_at.is_(None),
    sqlite_where=Grade.deleted_at.is_(None),
)


class StudentGrade(Base):
    __tablename__ = "student_grades"
    __table_args__ = (
        CheckConstraint("value >= 0", name="value"),
        CheckConstraint("semester IN (1, 2)", name="semester"),
    )

    student_grade_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    grade_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("grades.grade_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("students.student_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    value: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    academic_year_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("academic_years.academic_year_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    semester: Mapped[int] = mapped_column(Integer, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    grade: Mapped[Grade] = relationship(back_populates="student_grades", lazy="selectin")
    student: Mapped["Student"] = relationship(lazy="selectin")


Index(
    "uq_student_grades_active_identity",
    StudentGrade.grade_id,
    StudentGrade.student_id,
    StudentGrade.academic_year_id,
    StudentGrade.semester,
    unique=True,
    postgresql_where=StudentGrade.deleted_at.is_(None),
    sqlite_where=StudentGrade.deleted_at.is_(None),
)


class Exam(Base):
    __tablename__ = "exams"
    __table_args__ = (CheckConstraint("semester IN (1, 2)", name="semester"),)

    exam_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    grade_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("grades.grade_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    semester: Mapped[int] = mapped_column(Integer, nullable=False)
    academic_year_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("academic_years.academic_year_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    grade: Mapped[Grade] = relationship(back_populates="exams", lazy="selectin")
