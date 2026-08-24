"""Academic-year, class, and enrollment persistence models."""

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
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.people import Student, Teacher
    from app.models.teaching import ClassSubject

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class AcademicYear(Base):
    __tablename__ = "academic_years"
    __table_args__ = (
        CheckConstraint("start_date < end_date", name="ck_academic_year_dates"),
        UniqueConstraint("name", name="uq_academic_years_name"),
        UniqueConstraint("start_date", "end_date", name="uq_academic_years_dates"),
    )

    academic_year_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)

    classes: Mapped[list["Class"]] = relationship(back_populates="academic_year")


class Class(Base):
    __tablename__ = "classes"
    __table_args__ = (CheckConstraint("grade_level > 0", name="ck_classes_grade_level"),)

    class_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    academic_year_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("academic_years.academic_year_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    grade_level: Mapped[int] = mapped_column(Integer, nullable=False)
    supervisor_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("teachers.teacher_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    academic_year: Mapped[AcademicYear] = relationship(back_populates="classes", lazy="selectin")
    supervisor: Mapped["Teacher"] = relationship(lazy="selectin")
    enrollments: Mapped[list["Enrollment"]] = relationship(back_populates="class_")
    class_subjects: Mapped[list["ClassSubject"]] = relationship(back_populates="class_")


Index(
    "uq_classes_active_academic_year_name",
    Class.academic_year_id,
    Class.name,
    unique=True,
    postgresql_where=Class.deleted_at.is_(None),
    sqlite_where=Class.deleted_at.is_(None),
)


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("student_id", "class_id", name="uq_enrollments_student_class"),
    )

    enrollment_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("students.student_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    class_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("classes.class_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    student: Mapped["Student"] = relationship(back_populates="enrollments", lazy="selectin")
    class_: Mapped[Class] = relationship(back_populates="enrollments", lazy="selectin")
