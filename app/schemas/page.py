from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.schemas.absence import Absence
from app.schemas.classSubject import ClassSubject
from app.schemas.day import Day
from app.schemas.exam import Exam
from app.schemas.grade import Grade
from app.schemas.guardian import Guardian
from app.schemas.homework import Homework
from app.schemas.log import LogEntry
from app.schemas.notification import Notification
from app.schemas.pagination import PaginationMeta
from app.schemas.permission import Permission
from app.schemas.permissionMatrix import PermissionMatrixEntry
from app.schemas.role import Role
from app.schemas.student import Student
from app.schemas.studentGrade import StudentGrade
from app.schemas.studentHomework import StudentHomework
from app.schemas.teacher import Teacher
from app.schemas.classes import Class
from app.schemas.timetable import Timetable
from app.schemas.attachment import Attachment

class PagedTeachers(BaseModel):
    meta: PaginationMeta
    items: list[Teacher]

class PagedGuardians(BaseModel):
    meta: PaginationMeta
    items: list[Guardian]

class PagedStudents(BaseModel):
    meta: PaginationMeta
    items: list[Student]

class PagedClasses(BaseModel):
    meta: PaginationMeta
    items: list[Class]

class PagedClassSubjects(BaseModel):
    meta: PaginationMeta
    items: list[ClassSubject]

class PagedTimetable(BaseModel):
    meta: PaginationMeta
    items: list[Timetable]

class PagedHomework(BaseModel):
    meta: PaginationMeta
    items: list[Homework]

class PagedGrades(BaseModel):
    meta: PaginationMeta
    items: list[Grade]

class PagedAttachments(BaseModel):
    meta: PaginationMeta
    items: list[Attachment]

class PagedNotifications(BaseModel):
    meta: PaginationMeta
    items: list[Notification]

class PagedLogs(BaseModel):
    meta: PaginationMeta
    items: list[LogEntry]

class PagedRoles(BaseModel):
    meta: PaginationMeta
    items: list[Role]

class PagedPermissions(BaseModel):
    meta: PaginationMeta
    items: list[Permission]

class PagedPermissionMatrix(BaseModel):
    meta: PaginationMeta
    items: list[PermissionMatrixEntry]

class PagedDays(BaseModel):
    meta: PaginationMeta
    items: list[Day]

class PagedSessions(BaseModel):
    meta: PaginationMeta
    items: list[Session]

class PagedStudentHomework(BaseModel):
    meta: PaginationMeta
    items: list[StudentHomework]

class PagedStudentGrades(BaseModel):
    meta: PaginationMeta
    items: list[StudentGrade]

class PagedExams(BaseModel):
    meta: PaginationMeta
    items: list[Exam]

class PagedAbsences(BaseModel):
    meta: PaginationMeta
    items: list[Absence]