
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    get_linked_driver,
    require_roles,
)
from app.db.database import get_db
from app.models.user import User
from app.schemas.notification import (
    NotificationListResponse,
    NotificationResponse,
)
from app.services.notification_service import (
    get_notification,
    list_notifications,
    mark_all_notifications_as_read,
    mark_notification_as_read,
)

router = APIRouter(
    prefix="/notifications",
    tags=["Notification Management"],
)

STAFF_READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)

NOTIFICATION_UPDATE_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
)


@router.get(
    "/",
    response_model=NotificationListResponse,
)
def get_notifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    notification_type: str | None = None,
    severity: str | None = None,
    is_read: bool | None = None,
    driver_id: int | None = Query(None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "DRIVER":
        linked_driver = get_linked_driver(current_user, db)

        if (
            driver_id is not None
            and driver_id != linked_driver.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can access only your own notifications.",
            )

        driver_id = linked_driver.id

    elif current_user.role not in STAFF_READ_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view notifications.",
        )

    return list_notifications(
        db=db,
        page=page,
        page_size=page_size,
        notification_type=notification_type,
        severity=severity,
        is_read=is_read,
        driver_id=driver_id,
    )


@router.get(
    "/{notification_id}",
    response_model=NotificationResponse,
)
def get_notification_details(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notification = get_notification(db, notification_id)

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    if current_user.role == "DRIVER":
        linked_driver = get_linked_driver(current_user, db)

        if notification.driver_id != linked_driver.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can access only your own notifications.",
            )

    elif current_user.role not in STAFF_READ_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view notifications.",
        )

    return notification


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationResponse,
    dependencies=[
        Depends(require_roles(*NOTIFICATION_UPDATE_ROLES))
    ],
)
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
):
    notification = mark_notification_as_read(
        db,
        notification_id,
    )

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    return notification


@router.patch(
    "/read-all",
    dependencies=[
        Depends(require_roles(*NOTIFICATION_UPDATE_ROLES))
    ],
)
def mark_all_notifications_read(
    db: Session = Depends(get_db),
):
    updated_count = mark_all_notifications_as_read(db)

    return {
        "message": "Notifications marked as read.",
        "updated_count": updated_count,
    }
