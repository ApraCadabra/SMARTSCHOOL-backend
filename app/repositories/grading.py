"""Grade, student-grade, and exam persistence queries."""

from decimal import Decimal

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.academic import Class, Enrollment
from app.models.grading import Exam, Grade, StudentGrade
from app.models.people import Student
from app.models.teaching import ClassSubject, Subject


class GradingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_grade(
        self,
        grade_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> Grade | None:
        statement = (
            select(Grade).where(Grade.grade_id == grade_id).options(selectinload(Grade.subject))
        )
        if not include_deleted:
            statement = statement.where(Grade.deleted_at.is_(None))
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def teacher_teaches_subject(self, *, teacher_id: int, subject_id: int) -> bool:
        return (
            await self.session.scalar(
                select(ClassSubject.class_subject_id)
                .where(
                    ClassSubject.teacher_id == teacher_id,
                    ClassSubject.subject_id == subject_id,
                )
                .limit(1)
            )
        ) is not None

    async def list_grades(
        self,
        *,
        offset: int,
        limit: int,
        subject_id: int | None,
        grade_level: int | None,
        search: str | None = None,
        include_deleted: bool,
        teacher_id: int | None,
    ) -> tuple[list[Grade], int]:
        filters = [] if include_deleted else [Grade.deleted_at.is_(None)]
        filters.append(Subject.deleted_at.is_(None))
        if subject_id is not None:
            filters.append(Grade.subject_id == subject_id)
        if grade_level is not None:
            filters.append(Subject.grade_level == grade_level)
        if search:
            pattern = f"%{search.casefold()}%"
            filters.append(func.lower(Grade.name).like(pattern))
        statement = select(Grade).join(Grade.subject)
        count = select(func.count(Grade.grade_id)).join(Grade.subject)
        if teacher_id is not None:
            filters.append(ClassSubject.teacher_id == teacher_id)
            statement = statement.join(ClassSubject, ClassSubject.subject_id == Grade.subject_id)
            count = count.join(ClassSubject, ClassSubject.subject_id == Grade.subject_id).with_only_columns(
                func.count(func.distinct(Grade.grade_id))
            )
        statement = (
            statement.where(*filters)
            .options(selectinload(Grade.subject))
            .order_by(Grade.subject_id, Grade.name, Grade.grade_id)
            .offset(offset)
            .limit(limit)
        )
        count = count.where(*filters)
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def add_grade(self, grade: Grade) -> Grade:
        self.session.add(grade)
        await self.session.flush()
        return grade

    async def grade_value_total(
        self,
        subject_id: int,
        *,
        exclude_grade_id: int | None = None,
    ) -> Decimal:
        statement = select(func.coalesce(func.sum(Grade.value), 0)).where(
            Grade.subject_id == subject_id,
            Grade.deleted_at.is_(None),
        )
        if exclude_grade_id is not None:
            statement = statement.where(Grade.grade_id != exclude_grade_id)
        result = await self.session.scalar(statement)
        return Decimal(str(result or 0))

    async def grade_has_student_grades(self, grade_id: int) -> bool:
        return (
            await self.session.scalar(
                select(StudentGrade.student_grade_id)
                .where(StudentGrade.grade_id == grade_id)
                .limit(1)
            )
        ) is not None

    async def grade_has_value_above(self, grade_id: int, maximum: Decimal) -> bool:
        return (
            await self.session.scalar(
                select(StudentGrade.student_grade_id)
                .where(
                    StudentGrade.grade_id == grade_id,
                    StudentGrade.deleted_at.is_(None),
                    StudentGrade.value > maximum,
                )
                .limit(1)
            )
        ) is not None

    async def subject_has_grades(self, subject_id: int) -> bool:
        return (
            await self.session.scalar(
                select(Grade.grade_id).where(Grade.subject_id == subject_id).limit(1)
            )
        ) is not None

    async def get_student_grade(
        self,
        student_grade_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> StudentGrade | None:
        statement = (
            select(StudentGrade)
            .where(StudentGrade.student_grade_id == student_grade_id)
            .options(
                selectinload(StudentGrade.grade).selectinload(Grade.subject),
                selectinload(StudentGrade.student),
            )
        )
        if not include_deleted:
            statement = statement.where(StudentGrade.deleted_at.is_(None))
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def find_active_student_grade(
        self,
        grade_id: int,
        student_id: int,
        academic_year_id: int,
        semester: int,
        *,
        exclude_student_grade_id: int | None = None,
        for_update: bool = False,
    ) -> StudentGrade | None:
        statement = (
            select(StudentGrade)
            .where(
                StudentGrade.grade_id == grade_id,
                StudentGrade.student_id == student_id,
                StudentGrade.academic_year_id == academic_year_id,
                StudentGrade.semester == semester,
                StudentGrade.deleted_at.is_(None),
            )
            .options(
                selectinload(StudentGrade.grade).selectinload(Grade.subject),
                selectinload(StudentGrade.student),
            )
        )
        if exclude_student_grade_id is not None:
            statement = statement.where(StudentGrade.student_grade_id != exclude_student_grade_id)
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_student_grades(
        self,
        *,
        offset: int,
        limit: int,
        student_id: int | None,
        academic_year_id: int | None,
        semester: int | None,
        grade_id: int | None,
        subject_id: int | None,
        grade_level: int | None,
        class_id: int | None,
        include_deleted: bool,
        guardian_id: int | None,
        teacher_id: int | None,
    ) -> tuple[list[StudentGrade], int]:
        filters = [] if include_deleted else [StudentGrade.deleted_at.is_(None)]
        filters.extend(
            [Student.deleted_at.is_(None), Grade.deleted_at.is_(None), Subject.deleted_at.is_(None)]
        )
        if student_id is not None:
            filters.append(StudentGrade.student_id == student_id)
        if academic_year_id is not None:
            filters.append(StudentGrade.academic_year_id == academic_year_id)
        if semester is not None:
            filters.append(StudentGrade.semester == semester)
        if grade_id is not None:
            filters.append(StudentGrade.grade_id == grade_id)
        if subject_id is not None:
            filters.append(Grade.subject_id == subject_id)
        if grade_level is not None:
            filters.append(Subject.grade_level == grade_level)
        if class_id is not None:
            filters.extend(
                [
                    Enrollment.class_id == class_id,
                    Class.academic_year_id == StudentGrade.academic_year_id,
                ]
            )
        if guardian_id is not None:
            filters.append(Student.guardian_id == guardian_id)
        if teacher_id is not None:
            filters.extend(
                [
                    ClassSubject.teacher_id == teacher_id,
                    ClassSubject.subject_id == Grade.subject_id,
                    ClassSubject.class_id == Enrollment.class_id,
                ]
            )

        statement = (
            select(StudentGrade)
            .join(StudentGrade.student)
            .join(StudentGrade.grade)
            .join(Grade.subject)
            .where(*filters)
        )
        count_statement = (
            select(func.count(func.distinct(StudentGrade.student_grade_id)))
            .join(StudentGrade.student)
            .join(StudentGrade.grade)
            .join(Grade.subject)
            .where(*filters)
        )
        if teacher_id is not None or class_id is not None:
            statement = statement.join(Student.enrollments).join(Enrollment.class_)
            count_statement = count_statement.join(Student.enrollments).join(Enrollment.class_)
        if teacher_id is not None:
            statement = statement.join(Class.class_subjects)
            count_statement = count_statement.join(Class.class_subjects)
        statement = (
            statement.distinct()
            .options(
                selectinload(StudentGrade.grade).selectinload(Grade.subject),
                selectinload(StudentGrade.student),
            )
            .order_by(
                StudentGrade.academic_year_id.desc(),
                StudentGrade.semester,
                StudentGrade.student_grade_id,
            )
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count_statement)) or 0),
        )

    async def add_student_grade(self, student_grade: StudentGrade) -> StudentGrade:
        self.session.add(student_grade)
        await self.session.flush()
        return student_grade

    async def list_student_enrollments_in_year(
        self,
        student_id: int,
        academic_year_id: int,
    ) -> list[Enrollment]:
        return list(
            (
                await self.session.scalars(
                    select(Enrollment)
                    .join(Enrollment.class_)
                    .join(Enrollment.student)
                    .where(
                        Enrollment.student_id == student_id,
                        Class.academic_year_id == academic_year_id,
                        Class.deleted_at.is_(None),
                        Student.deleted_at.is_(None),
                    )
                    .options(selectinload(Enrollment.class_), selectinload(Enrollment.student))
                )
            ).all()
        )

    async def get_student_enrollment_in_year(
        self,
        student_id: int,
        academic_year_id: int,
    ) -> Enrollment | None:
        rows = await self.list_student_enrollments_in_year(student_id, academic_year_id)
        return rows[0] if len(rows) == 1 else None

    async def teacher_teaches_subject_in_class(
        self,
        *,
        teacher_id: int,
        class_id: int,
        subject_id: int,
    ) -> bool:
        return (
            await self.session.scalar(
                select(ClassSubject.class_subject_id)
                .where(
                    ClassSubject.teacher_id == teacher_id,
                    ClassSubject.class_id == class_id,
                    ClassSubject.subject_id == subject_id,
                )
                .limit(1)
            )
        ) is not None

    async def get_exam(
        self,
        exam_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> Exam | None:
        statement = select(Exam).where(Exam.exam_id == exam_id).options(selectinload(Exam.grade))
        if not include_deleted:
            statement = statement.where(Exam.deleted_at.is_(None))
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_exams(
        self,
        *,
        offset: int,
        limit: int,
        academic_year_id: int | None,
        semester: int | None,
        subject_id: int | None,
        grade_level: int | None,
        class_id: int | None,
        include_deleted: bool,
        guardian_id: int | None,
    ) -> tuple[list[Exam], int]:
        filters = [] if include_deleted else [Exam.deleted_at.is_(None)]
        filters.extend([Grade.deleted_at.is_(None), Subject.deleted_at.is_(None)])
        if academic_year_id is not None:
            filters.append(Exam.academic_year_id == academic_year_id)
        if semester is not None:
            filters.append(Exam.semester == semester)
        if subject_id is not None:
            filters.append(Grade.subject_id == subject_id)
        if grade_level is not None:
            filters.append(Subject.grade_level == grade_level)
        if class_id is not None:
            filters.append(
                exists(
                    select(Class.class_id).where(
                        Class.class_id == class_id,
                        Class.deleted_at.is_(None),
                        Class.academic_year_id == Exam.academic_year_id,
                        Class.grade_level == Subject.grade_level,
                    )
                )
            )
        if guardian_id is not None:
            filters.append(
                exists(
                    select(Enrollment.enrollment_id)
                    .join(Enrollment.student)
                    .join(Enrollment.class_)
                    .where(
                        Student.guardian_id == guardian_id,
                        Student.deleted_at.is_(None),
                        Class.deleted_at.is_(None),
                        Class.academic_year_id == Exam.academic_year_id,
                        Class.grade_level == Subject.grade_level,
                    )
                )
            )
        statement = (
            select(Exam)
            .join(Exam.grade)
            .join(Grade.subject)
            .where(*filters)
            .options(selectinload(Exam.grade))
            .order_by(Exam.date.desc(), Exam.exam_id.desc())
            .offset(offset)
            .limit(limit)
        )
        count = (
            select(func.count(Exam.exam_id)).join(Exam.grade).join(Grade.subject).where(*filters)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def guardian_has_student_for_exam(
        self,
        *,
        guardian_id: int,
        academic_year_id: int,
        grade_level: int,
    ) -> bool:
        return (
            await self.session.scalar(
                select(Enrollment.enrollment_id)
                .join(Enrollment.student)
                .join(Enrollment.class_)
                .where(
                    Student.guardian_id == guardian_id,
                    Student.deleted_at.is_(None),
                    Class.deleted_at.is_(None),
                    Class.academic_year_id == academic_year_id,
                    Class.grade_level == grade_level,
                )
                .limit(1)
            )
        ) is not None

    async def add_exam(self, exam: Exam) -> Exam:
        self.session.add(exam)
        await self.session.flush()
        return exam

    async def academic_year_has_student_grades_or_exams(self, academic_year_id: int) -> bool:
        student_grade = await self.session.scalar(
            select(StudentGrade.student_grade_id)
            .where(StudentGrade.academic_year_id == academic_year_id)
            .limit(1)
        )
        if student_grade is not None:
            return True
        return (
            await self.session.scalar(
                select(Exam.exam_id).where(Exam.academic_year_id == academic_year_id).limit(1)
            )
        ) is not None
