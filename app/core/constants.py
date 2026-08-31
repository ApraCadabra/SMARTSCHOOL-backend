"""Application-wide immutable domain constants."""

from enum import StrEnum


class Gender(StrEnum):
    MALE = "MALE"
    FEMALE = "FEMALE"


class Weekday(StrEnum):
    SUNDAY = "SUNDAY"
    MONDAY = "MONDAY"
    TUESDAY = "TUESDAY"
    WEDNESDAY = "WEDNESDAY"
    THURSDAY = "THURSDAY"
    FRIDAY = "FRIDAY"
    SATURDAY = "SATURDAY"


class AttendanceStatus(StrEnum):
    ABSENT = "ABSENT"
    EXCUSED_ABSENCE = "EXCUSED_ABSENCE"
    LATE = "LATE"


class NotificationType(StrEnum):
    """Stable event identifiers used by the notification subsystem."""

    HOMEWORK_CREATED = "HOMEWORK_CREATED"
    HOMEWORK_UPDATED = "HOMEWORK_UPDATED"
    STUDENT_GRADE_CREATED = "STUDENT_GRADE_CREATED"
    STUDENT_GRADE_UPDATED = "STUDENT_GRADE_UPDATED"
    EXAM_CREATED = "EXAM_CREATED"
    EXAM_UPDATED = "EXAM_UPDATED"
    TIMETABLE_CHANGED = "TIMETABLE_CHANGED"


PERMISSION_CATALOG = (
    "users.read",
    "users.manage",
    "roles.manage",
    "teachers.read",
    "teachers.manage",
    "guardians.read",
    "guardians.manage",
    "academic_years.read",
    "academic_years.manage",
    "students.read",
    "students.manage",
    "students.verify",
    "enrollments.read",
    "enrollments.manage",
    "classes.read",
    "classes.manage",
    "subjects.read",
    "subjects.manage",
    "timetable.read",
    "timetable.manage",
    "attendance.read",
    "attendance.mark",
    "attendance.override",
    "homework.read",
    "homework.manage",
    "grades.read",
    "grades.manage",
    "student_grades.read",
    "student_grades.manage",
    "exams.read",
    "exams.manage",
    "attachments.read",
    "attachments.manage",
    "imports.students",
    "reports.read",
    "audit_logs.read",
    "dashboard.read",
)
