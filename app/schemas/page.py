"""Concrete paginated response envelopes from the OpenAPI contract."""

from app.schemas.absence import AttendanceException
from app.schemas.academic_year import AcademicYear
from app.schemas.attachment import Attachment
from app.schemas.classes import Class
from app.schemas.classSubject import ClassSubject
from app.schemas.day import Day
from app.schemas.enrollment import Enrollment
from app.schemas.exam import Exam
from app.schemas.grade import Grade
from app.schemas.guardian import Guardian
from app.schemas.homework import Homework
from app.schemas.log import AuditLog
from app.schemas.notification import Notification
from app.schemas.pagination import PaginatedEnvelope
from app.schemas.permission import Permission
from app.schemas.role import Role
from app.schemas.session import Session
from app.schemas.student import Student
from app.schemas.studentGrade import StudentGrade
from app.schemas.studentHomework import StudentHomework
from app.schemas.subject import Subject
from app.schemas.teacher import Teacher
from app.schemas.timetable import Timetable
from app.schemas.user import User


class PagedUsers(PaginatedEnvelope[User]):
    pass


class PagedTeachers(PaginatedEnvelope[Teacher]):
    pass


class PagedGuardians(PaginatedEnvelope[Guardian]):
    pass


class PagedAcademicYears(PaginatedEnvelope[AcademicYear]):
    pass


class PagedStudents(PaginatedEnvelope[Student]):
    pass


class PagedEnrollments(PaginatedEnvelope[Enrollment]):
    pass


class PagedSubjects(PaginatedEnvelope[Subject]):
    pass


class PagedClassSubjects(PaginatedEnvelope[ClassSubject]):
    pass


class PagedDays(PaginatedEnvelope[Day]):
    pass


class PagedSessions(PaginatedEnvelope[Session]):
    pass


class PagedTimetables(PaginatedEnvelope[Timetable]):
    pass


class PagedAttendanceExceptions(PaginatedEnvelope[AttendanceException]):
    pass


class PagedHomeworks(PaginatedEnvelope[Homework]):
    pass


class PagedStudentHomeworks(PaginatedEnvelope[StudentHomework]):
    pass


class PagedGrades(PaginatedEnvelope[Grade]):
    pass


class PagedStudentGrades(PaginatedEnvelope[StudentGrade]):
    pass


class PagedExams(PaginatedEnvelope[Exam]):
    pass


class PagedAttachments(PaginatedEnvelope[Attachment]):
    pass


class PagedAuditLogs(PaginatedEnvelope[AuditLog]):
    pass


class PagedNotifications(PaginatedEnvelope[Notification]):
    pass


class PagedClasses(PaginatedEnvelope[Class]):
    pass


class PagedRoles(PaginatedEnvelope[Role]):
    pass


class PagedPermissions(PaginatedEnvelope[Permission]):
    pass
