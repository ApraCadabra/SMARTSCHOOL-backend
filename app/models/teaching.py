"""Subject, teaching-assignment, and scheduling-slot persistence models."""

from datetime import datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import Weekday
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.academic import Class
    from app.models.grading import Grade
    from app.models.homework import Homework
    from app.models.people import Teacher
    from app.models.timetable import Timetable

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class Subject(Base):
    __tablename__ = "subjects"
    __table_args__ = (
        CheckConstraint("grade_level > 0", name="grade_level"),
        CheckConstraint("total_grade > 0", name="total_grade"),
        CheckConstraint("number_of_sessions > 0", name="number_of_sessions"),
    )

    subject_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    grade_level: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    total_grade: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    number_of_sessions: Mapped[int] = mapped_column(Integer, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    class_subjects: Mapped[list["ClassSubject"]] = relationship(back_populates="subject")
    grades: Mapped[list["Grade"]] = relationship(back_populates="subject")


Index(
    "uq_subjects_active_grade_level_name",
    Subject.grade_level,
    Subject.name,
    unique=True,
    postgresql_where=Subject.deleted_at.is_(None),
    sqlite_where=Subject.deleted_at.is_(None),
)


class ClassSubject(Base):
    __tablename__ = "class_subjects"
    __table_args__ = (
        UniqueConstraint("class_id", "subject_id", name="uq_class_subjects_class_subject"),
    )

    class_subject_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    class_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("classes.class_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("subjects.subject_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    teacher_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("teachers.teacher_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    class_: Mapped["Class"] = relationship(back_populates="class_subjects", lazy="selectin")
    subject: Mapped[Subject] = relationship(back_populates="class_subjects", lazy="selectin")
    teacher: Mapped["Teacher"] = relationship(back_populates="class_subjects", lazy="selectin")
    homeworks: Mapped[list["Homework"]] = relationship(back_populates="class_subject")
    timetable_entries: Mapped[list["Timetable"]] = relationship(back_populates="class_subject")


class Day(Base):
    __tablename__ = "days"
    __table_args__ = (
        CheckConstraint(
            "day IN ('SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY')",
            name="weekday",
        ),
    )

    day_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    day: Mapped[Weekday] = mapped_column(
        Enum(Weekday, name="school_weekday", native_enum=False, create_constraint=False),
        nullable=False,
        unique=True,
    )

    sessions: Mapped[list["Session"]] = relationship(
        back_populates="day",
        cascade="all, delete-orphan",
    )


class Session(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        CheckConstraint("start_time < end_time", name="time_order"),
        UniqueConstraint("day_id", "start_time", "end_time", name="uq_sessions_day_times"),
    )

    session_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    day_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("days.day_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    day: Mapped[Day] = relationship(back_populates="sessions", lazy="selectin")
    teacher_availabilities: Mapped[list["TeacherAvailability"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    timetable_entries: Mapped[list["Timetable"]] = relationship(back_populates="session")


class TeacherAvailability(Base):
    __tablename__ = "teacher_availability"

    teacher_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("teachers.teacher_id", ondelete="RESTRICT"),
        primary_key=True,
    )
    session_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("sessions.session_id", ondelete="CASCADE"),
        primary_key=True,
    )

    teacher: Mapped["Teacher"] = relationship(back_populates="availabilities")
    session: Mapped[Session] = relationship(
        back_populates="teacher_availabilities", lazy="selectin"
    )
