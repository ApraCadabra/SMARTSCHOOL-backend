"""Top-level API router."""

from fastapi import APIRouter

from app.api.routes.academic import router as academic_router
from app.api.routes.admin import router as admin_router
from app.api.routes.attachments import router as attachments_router
from app.api.routes.attendance import router as attendance_router
from app.api.routes.auth import router as auth_router
from app.api.routes.grading import router as grading_router
from app.api.routes.health import router as health_router
from app.api.routes.homework import router as homework_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.people import router as people_router
from app.api.routes.rbac import router as rbac_router
from app.api.routes.teaching import router as teaching_router
from app.api.routes.timetable import router as timetable_router
from app.api.routes.users import router as users_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(rbac_router)
api_router.include_router(people_router)
api_router.include_router(academic_router)
api_router.include_router(teaching_router)
api_router.include_router(timetable_router)
api_router.include_router(attendance_router)
api_router.include_router(attachments_router)
api_router.include_router(homework_router)
api_router.include_router(notifications_router)
api_router.include_router(grading_router)
api_router.include_router(admin_router)
