"""Teacher, guardian, and student persistence models."""

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import Gender
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.academic import Enrollment
    from app.models.attendance import AttendanceException
    from app.models.homework import StudentHomework
    from app.models.teaching import ClassSubject, TeacherAvailability
    from app.models.user import User

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class Teacher(Base):
    __tablename__ = "teachers"

    teacher_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
        index=True,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    user: Mapped["User"] = relationship(foreign_keys=[user_id], lazy="selectin")
    class_subjects: Mapped[list["ClassSubject"]] = relationship(back_populates="teacher")
    availabilities: Mapped[list["TeacherAvailability"]] = relationship(back_populates="teacher")


class Guardian(Base):
    __tablename__ = "guardians"

    guardian_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
        index=True,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    user: Mapped["User"] = relationship(foreign_keys=[user_id], lazy="selectin")
    students: Mapped[list["Student"]] = relationship(back_populates="guardian")


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (CheckConstraint("gender IN ('MALE', 'FEMALE')", name="student_gender"),)

    student_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    guardian_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("guardians.guardian_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    address: Mapped[str | None] = mapped_column(String)
    gender: Mapped[Gender] = mapped_column(
        Enum(Gender, name="student_gender", native_enum=False, create_constraint=False),
        nullable=False,
    )
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    is_verified: Mapped[bool] = mapped_column(
        nullable=False, default=True, server_default=text("true")
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(
        BIGINT,
        ForeignKey("users.user_id", ondelete="SET NULL"),
    )

    guardian: Mapped[Guardian] = relationship(back_populates="students", lazy="selectin")
    enrollments: Mapped[list["Enrollment"]] = relationship(back_populates="student")
    attendance_exceptions: Mapped[list["AttendanceException"]] = relationship(
        back_populates="student"
    )
    homework_assignments: Mapped[list["StudentHomework"]] = relationship(back_populates="student")
