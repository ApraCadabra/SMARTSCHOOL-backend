"""Database models imported so SQLAlchemy and Alembic discover all tables."""

from app.models.academic import AcademicYear, Class, Enrollment
from app.models.attachment import Attachment
from app.models.attendance import AttendanceException
from app.models.audit_log import AuditLog
from app.models.grading import Exam, Grade, StudentGrade
from app.models.homework import Homework, StudentHomework
from app.models.import_job import ImportJob
from app.models.notification import Notification
from app.models.people import Guardian, Student, Teacher
from app.models.rbac import Permission, PermissionMatrix, Role
from app.models.teaching import ClassSubject, Day, Session, Subject, TeacherAvailability
from app.models.timetable import Timetable
from app.models.user import AuthSession, User

__all__ = [
    "AcademicYear",
    "Attachment",
    "AttendanceException",
    "AuditLog",
    "AuthSession",
    "Class",
    "ClassSubject",
    "Day",
    "Enrollment",
    "Exam",
    "Grade",
    "Guardian",
    "Homework",
    "ImportJob",
    "Notification",
    "Permission",
    "PermissionMatrix",
    "Role",
    "Session",
    "Student",
    "StudentGrade",
    "StudentHomework",
    "Subject",
    "Teacher",
    "TeacherAvailability",
    "Timetable",
    "User",
]
