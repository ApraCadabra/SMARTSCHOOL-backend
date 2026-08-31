"""Authenticated users' in-app notification endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.dependencies.auth import CurrentPrincipal
from app.dependencies.services import get_notification_service
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.notification import (
    MarkAllNotificationsReadResponse,
    Notification,
    UnreadNotificationCount,
)
from app.schemas.page import PagedNotifications
from app.services.notifications import NotificationService

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
NotificationServiceDependency = Annotated[NotificationService, Depends(get_notification_service)]


@router.get("/notifications", response_model=PagedNotifications, tags=["Notifications"])
async def list_notifications(
    principal: CurrentPrincipal,
    service: NotificationServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    unread_only: bool = False,
) -> PagedNotifications:
    return await service.list_mine(
        principal, page=page, page_size=page_size, unread_only=unread_only
    )


@router.get(
    "/notifications/unread-count",
    response_model=UnreadNotificationCount,
    tags=["Notifications"],
)
async def unread_notification_count(
    principal: CurrentPrincipal, service: NotificationServiceDependency
) -> UnreadNotificationCount:
    return await service.unread_count(principal)


@router.patch(
    "/notifications/{notification_id}/read", response_model=Notification, tags=["Notifications"]
)
async def mark_notification_read(
    notification_id: Annotated[int, Path(gt=0)],
    principal: CurrentPrincipal,
    service: NotificationServiceDependency,
) -> Notification:
    return await service.mark_read(principal, notification_id)


@router.post(
    "/notifications/mark-all-read",
    response_model=MarkAllNotificationsReadResponse,
    tags=["Notifications"],
)
async def mark_all_notifications_read(
    principal: CurrentPrincipal, service: NotificationServiceDependency
) -> MarkAllNotificationsReadResponse:
    return await service.mark_all_read(principal)
