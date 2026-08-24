"""Business rules and application workflows."""

from app.services.academic import AcademicService
from app.services.attendance import AttendanceService
from app.services.homework import HomeworkService
from app.services.people import PeopleService
from app.services.teaching import TeachingService

__all__ = [
    "AcademicService",
    "AttendanceService",
    "HomeworkService",
    "PeopleService",
    "TeachingService",
]
