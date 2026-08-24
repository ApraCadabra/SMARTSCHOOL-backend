"""Read-oriented aggregation queries for reporting and the dashboard."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import AttendanceStatus
from app.models.academic import Class, Enrollment
from app.models.attendance import AttendanceException
from app.models.grading import Grade, StudentGrade
from app.models.people import Student, Teacher
from app.models.teaching import ClassSubject, Subject


class AdminRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def dashboard_counts(
        self, *, academic_year_id: int | None, today: date
    ) -> dict[str, int]:
        class_filters = [Class.deleted_at.is_(None)]
        if academic_year_id is not None:
            class_filters.append(Class.academic_year_id == academic_year_id)
        students = (
            select(func.count(func.distinct(Enrollment.student_id)))
            .join(Enrollment.class_)
            .join(Enrollment.student)
            .where(*class_filters, Student.deleted_at.is_(None))
        )
        classes = select(func.count(Class.class_id)).where(*class_filters)
        teachers = select(func.count(Teacher.teacher_id)).where(Teacher.deleted_at.is_(None))
        attendance_base = (
            select(func.count(func.distinct(AttendanceException.attendance_exception_id)))
            .join(AttendanceException.student)
            .join(Student.enrollments)
            .join(Enrollment.class_)
            .where(AttendanceException.date == today, Student.deleted_at.is_(None), *class_filters)
        )
        absent = attendance_base.where(
            AttendanceException.status.in_(
                (AttendanceStatus.ABSENT, AttendanceStatus.EXCUSED_ABSENCE)
            )
        )
        late = attendance_base.where(AttendanceException.status == AttendanceStatus.LATE)
        return {
            "students": int((await self.session.scalar(students)) or 0),
            "teachers": int((await self.session.scalar(teachers)) or 0),
            "classes": int((await self.session.scalar(classes)) or 0),
            "absent_today": int((await self.session.scalar(absent)) or 0),
            "late_today": int((await self.session.scalar(late)) or 0),
        }

    async def report_enrollment(self, student_id: int, academic_year_id: int) -> Enrollment | None:
        return await self.session.scalar(
            select(Enrollment)
            .join(Enrollment.class_)
            .where(
                Enrollment.student_id == student_id,
                Class.academic_year_id == academic_year_id,
            )
            .options(selectinload(Enrollment.class_))
        )

    async def report_class_subjects(self, class_id: int) -> list[ClassSubject]:
        return list(
            (
                await self.session.scalars(
                    select(ClassSubject)
                    .join(ClassSubject.subject)
                    .where(Subject.deleted_at.is_(None), ClassSubject.class_id == class_id)
                    .options(selectinload(ClassSubject.subject))
                    .order_by(Subject.name, ClassSubject.class_subject_id)
                )
            ).all()
        )

    async def report_grades(self, subject_id: int) -> list[Grade]:
        return list(
            (
                await self.session.scalars(
                    select(Grade)
                    .where(Grade.subject_id == subject_id, Grade.deleted_at.is_(None))
                    .order_by(Grade.grade_id)
                )
            ).all()
        )

    async def report_student_grades(
        self, *, student_id: int, academic_year_id: int, semester: int, grade_ids: list[int]
    ) -> list[StudentGrade]:
        if not grade_ids:
            return []
        return list(
            (
                await self.session.scalars(
                    select(StudentGrade).where(
                        StudentGrade.student_id == student_id,
                        StudentGrade.academic_year_id == academic_year_id,
                        StudentGrade.semester == semester,
                        StudentGrade.grade_id.in_(grade_ids),
                        StudentGrade.deleted_at.is_(None),
                    )
                )
            ).all()
        )
