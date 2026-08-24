"""Database models imported so SQLAlchemy and Alembic discover all tables."""

from app.models.academic import AcademicYear, Class, Enrollment
from app.models.audit_log import AuditLog
from app.models.people import Guardian, Student, Teacher
from app.models.rbac import Permission, PermissionMatrix, Role
from app.models.teaching import ClassSubject, Day, Session, Subject, TeacherAvailability
from app.models.user import AuthSession, User

__all__ = [
    "AcademicYear",
    "AuditLog",
    "AuthSession",
    "Class",
    "ClassSubject",
    "Day",
    "Enrollment",
    "Guardian",
    "Permission",
    "PermissionMatrix",
    "Role",
    "Session",
    "Student",
    "Subject",
    "Teacher",
    "TeacherAvailability",
    "User",
]
