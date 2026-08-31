"""FastAPI service-construction dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.rate_limit import login_rate_limiter
from app.db.session import get_db
from app.services.academic import AcademicService
from app.services.admin import AdminService
from app.services.attachments import AttachmentService
from app.services.attendance import AttendanceService
from app.services.auth import AuthService
from app.services.grading import GradingService
from app.services.homework import HomeworkService
from app.services.imports import ImportService
from app.services.notifications import NotificationService
from app.services.people import PeopleService
from app.services.rbac import RBACService
from app.services.teaching import TeachingService
from app.services.timetable import TimetableService
from app.services.users import UserService

DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
ApplicationSettings = Annotated[Settings, Depends(get_settings)]


def get_auth_service(
    session: DatabaseSession,
    settings: ApplicationSettings,
) -> AuthService:
    return AuthService(session, settings, login_rate_limiter)


def get_attachment_service(
    session: DatabaseSession,
    settings: ApplicationSettings,
) -> AttachmentService:
    return AttachmentService(session, settings)


def get_admin_service(session: DatabaseSession, settings: ApplicationSettings) -> AdminService:
    return AdminService(session, settings)


def get_import_service(session: DatabaseSession) -> ImportService:
    return ImportService(session)


def get_user_service(session: DatabaseSession, settings: ApplicationSettings) -> UserService:
    return UserService(session, settings)


def get_rbac_service(session: DatabaseSession, settings: ApplicationSettings) -> RBACService:
    return RBACService(session, settings)


def get_people_service(session: DatabaseSession, settings: ApplicationSettings) -> PeopleService:
    return PeopleService(session, settings)


def get_academic_service(session: DatabaseSession) -> AcademicService:
    return AcademicService(session)


def get_attendance_service(session: DatabaseSession) -> AttendanceService:
    return AttendanceService(session)


def get_homework_service(session: DatabaseSession) -> HomeworkService:
    return HomeworkService(session)


def get_notification_service(session: DatabaseSession) -> NotificationService:
    return NotificationService(session)


def get_grading_service(session: DatabaseSession) -> GradingService:
    return GradingService(session)


def get_teaching_service(
    session: DatabaseSession,
    settings: ApplicationSettings,
) -> TeachingService:
    return TeachingService(session, settings)


def get_timetable_service(session: DatabaseSession) -> TimetableService:
    return TimetableService(session)
