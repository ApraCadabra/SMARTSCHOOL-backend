"""Reporting, dashboard, and append-only audit-log application services."""

import re
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ApplicationError, ConflictError, ForbiddenError, NotFoundError
from app.models.people import Student
from app.repositories.academic import AcademicRepository
from app.repositories.admin import AdminRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.people import PeopleRepository
from app.repositories.teaching import TeachingRepository
from app.schemas.dashboard import DashboardSummary
from app.schemas.log import AuditLog
from app.schemas.page import PagedAuditLogs
from app.services.auth import Principal
from app.services.pagination import pagination_meta


class AdminService:
    _ARABIC_CHARACTERS = re.compile(r"[\u0600-\u06FF]")

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.academic = AcademicRepository(session)
        self.admin = AdminRepository(session)
        self.audit_logs = AuditLogRepository(session)
        self.people = PeopleRepository(session)
        self.teaching = TeachingRepository(session)

    async def dashboard_summary(
        self, *, academic_year_id: int | None, actor: Principal
    ) -> DashboardSummary:
        return DashboardSummary(
            **(
                await self.admin.dashboard_counts(
                    academic_year_id=academic_year_id, today=date.today()
                )
            )
        )

    async def list_audit_logs(
        self,
        *,
        page: int,
        page_size: int,
        user_id: int | None,
        action: str | None,
        table_name: str | None,
        foreign_key_id: int | None,
        date_from: datetime | None,
        date_to: datetime | None,
    ) -> PagedAuditLogs:
        rows, total = await self.audit_logs.list(
            offset=(page - 1) * page_size,
            limit=page_size,
            user_id=user_id,
            action=action,
            table_name=table_name,
            foreign_key_id=foreign_key_id,
            date_from=date_from,
            date_to=date_to,
        )
        return PagedAuditLogs(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_audit_log(self, audit_log_id: int) -> AuditLog:
        row = await self.audit_logs.get(audit_log_id)
        if row is None:
            raise NotFoundError("Audit log not found", code="AUDIT_LOG_NOT_FOUND")
        return row

    async def report_card(
        self,
        *,
        student_id: int,
        academic_year_id: int,
        semester: int,
        actor: Principal,
    ) -> bytes:
        student = await self.people.get_student(student_id, include_deleted=True)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        academic_year = await self.academic.get_academic_year(academic_year_id)
        if academic_year is None:
            raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        enrollment = await self.admin.report_enrollment(student_id, academic_year_id)
        if enrollment is None:
            raise NotFoundError(
                "Student has no enrollment in this academic year",
                code="REPORT_ENROLLMENT_NOT_FOUND",
            )
        await self._authorize_report(student, enrollment.class_id, actor)
        class_subjects = await self.admin.report_class_subjects(enrollment.class_id)
        rows: list[tuple[str, Decimal, Decimal]] = []
        missing: list[dict[str, object]] = []
        for assignment in class_subjects:
            definitions = await self.admin.report_grades(assignment.subject_id)
            maximum = sum((Decimal(str(item.value)) for item in definitions), Decimal("0"))
            subject_total = Decimal(str(assignment.subject.total_grade))
            if maximum != subject_total:
                missing.append(
                    {
                        "subject": assignment.subject.name,
                        "reason": "grade definitions do not equal subject total",
                    }
                )
                continue
            grades = await self.admin.report_student_grades(
                student_id=student_id,
                academic_year_id=academic_year_id,
                semester=semester,
                grade_ids=[item.grade_id for item in definitions],
            )
            by_grade_id = {item.grade_id: Decimal(str(item.value)) for item in grades}
            absent = [item.name for item in definitions if item.grade_id not in by_grade_id]
            if absent:
                missing.append(
                    {
                        "subject": assignment.subject.name,
                        "reason": "missing components",
                        "components": absent,
                    }
                )
                continue
            rows.append((assignment.subject.name, sum(by_grade_id.values()), subject_total))
        if missing:
            raise ConflictError("Report card is incomplete", code="REPORT_CARD_INCOMPLETE")
        return self._render_pdf(student, enrollment.class_.name, academic_year.name, semester, rows)

    async def _authorize_report(self, student: Student, class_id: int, actor: Principal) -> None:
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            if student.guardian_id != guardian.guardian_id:
                raise ForbiddenError("Guardians may generate only linked child reports")
            return
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is not None:
            assignments, _ = await self.teaching.list_class_subjects(
                offset=0,
                limit=1,
                class_id=class_id,
                subject_id=None,
                teacher_id=teacher.teacher_id,
                guardian_id=None,
                scoped_teacher_id=None,
            )
            if not assignments:
                raise ForbiddenError("Teacher is not assigned to the student's class")

    def _render_pdf(
        self,
        student: Student,
        class_name: str,
        academic_year_name: str,
        semester: int,
        rows: list[tuple[str, Decimal, Decimal]],
    ) -> bytes:
        arabic_font_path = Path(self.settings.report_font_path)
        latin_font_path = Path(self.settings.report_latin_font_path)
        if not arabic_font_path.is_file() or not latin_font_path.is_file():
            raise ApplicationError(
                "Configured report font is unavailable", code="REPORT_FONT_UNAVAILABLE"
            )
        arabic_font_name = "SmartSchoolArabic"
        latin_font_name = "SmartSchoolLatin"
        if arabic_font_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(arabic_font_name, str(arabic_font_path)))
        if latin_font_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(latin_font_name, str(latin_font_path)))
        stream = BytesIO()
        canvas = Canvas(stream, pagesize=A4)
        width, height = A4
        canvas.setTitle("SmartSchool Report Card")
        self._draw_right_text(
            canvas,
            width - 20 * mm,
            height - 25 * mm,
            "بطاقة علامات الطالب",
            18,
            arabic_font_name,
            latin_font_name,
        )
        details = [
            ("الطالب:", student.name),
            ("الصف:", class_name),
            ("العام الدراسي:", academic_year_name),
            ("الفصل الدراسي:", str(semester)),
        ]
        y = height - 42 * mm
        for label, value in details:
            self._draw_labeled_value(
                canvas,
                width - 20 * mm,
                y,
                label,
                value,
                11,
                arabic_font_name,
                latin_font_name,
            )
            y -= 8 * mm
        y -= 4 * mm
        self._draw_right_text(
            canvas, width - 20 * mm, y, "المادة", 12, arabic_font_name, latin_font_name
        )
        self._draw_right_text(
            canvas, width - 90 * mm, y, "النتيجة", 12, arabic_font_name, latin_font_name
        )
        self._draw_right_text(
            canvas, width - 130 * mm, y, "النهاية العظمى", 12, arabic_font_name, latin_font_name
        )
        y -= 7 * mm
        canvas.line(20 * mm, y, width - 20 * mm, y)
        for subject_name, result, maximum in rows:
            y -= 8 * mm
            if y < 22 * mm:
                canvas.showPage()
                y = height - 25 * mm
            self._draw_right_text(
                canvas,
                width - 20 * mm,
                y,
                subject_name,
                10,
                arabic_font_name,
                latin_font_name,
            )
            self._draw_right_text(
                canvas,
                width - 90 * mm,
                y,
                self._format_decimal(result),
                10,
                arabic_font_name,
                latin_font_name,
            )
            self._draw_right_text(
                canvas,
                width - 130 * mm,
                y,
                self._format_decimal(maximum),
                10,
                arabic_font_name,
                latin_font_name,
            )
        canvas.save()
        return stream.getvalue()

    @classmethod
    def _draw_right_text(
        cls,
        canvas: Canvas,
        x: float,
        y: float,
        value: str,
        size: int,
        arabic_font_name: str,
        latin_font_name: str,
    ) -> None:
        font_name, display_value = cls._font_and_display(value, arabic_font_name, latin_font_name)
        canvas.setFont(font_name, size)
        canvas.drawRightString(x, y, display_value)

    @classmethod
    def _draw_labeled_value(
        cls,
        canvas: Canvas,
        x: float,
        y: float,
        label: str,
        value: str,
        size: int,
        arabic_font_name: str,
        latin_font_name: str,
    ) -> None:
        label_font, label_display = cls._font_and_display(label, arabic_font_name, latin_font_name)
        value_font, value_display = cls._font_and_display(value, arabic_font_name, latin_font_name)
        canvas.setFont(label_font, size)
        canvas.drawRightString(x, y, label_display)
        label_width = pdfmetrics.stringWidth(label_display, label_font, size)
        canvas.setFont(value_font, size)
        canvas.drawRightString(x - label_width - 3 * mm, y, value_display)

    @classmethod
    def _font_and_display(
        cls, value: str, arabic_font_name: str, latin_font_name: str
    ) -> tuple[str, str]:
        if cls._ARABIC_CHARACTERS.search(value):
            return arabic_font_name, cls._rtl(value)
        return latin_font_name, value

    @staticmethod
    def _format_decimal(value: Decimal) -> str:
        fixed = format(value, "f")
        return fixed.rstrip("0").rstrip(".") if "." in fixed else fixed

    @staticmethod
    def _rtl(value: str) -> str:
        return get_display(arabic_reshaper.reshape(value))
