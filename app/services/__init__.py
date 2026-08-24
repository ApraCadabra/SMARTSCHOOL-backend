"""Business rules and application workflows."""

from app.services.academic import AcademicService
from app.services.people import PeopleService
from app.services.teaching import TeachingService

__all__ = ["AcademicService", "PeopleService", "TeachingService"]
