from datetime import datetime, timezone
import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.schemas.notification import NotificationCreate


def create_notification(
    db: Session,
    notification_data: NotificationCreate,
) -> Notification:
    notification = Notification(**notification_data.model_dump())

    db.add(notification)
    db.commit()
    db.refresh(notification)

    return notification


def get_notification(
    db: Session,
    notification_id: int,
) -> Notification | None:
    return db.scalar(
        select(Notification).where(Notification.id == notification_id)
    )


def list_notifications(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    notification_type: str | None = None,
    severity: str | None = None,
    is_read: bool | None = None,
    driver_id: int | None = None,
) -> dict:
    query = select(Notification)

    if notification_type:
        query = query.where(
            Notification.notification_type == notification_type
        )

    if severity:
        query = query.where(Notification.severity == severity)

    if is_read is not None:
        query = query.where(Notification.is_read == is_read)

    if driver_id is not None:
        query = query.where(Notification.driver_id == driver_id)

    total_records = db.scalar(
        select(func.count()).select_from(query.subquery())
    ) or 0

    total_pages = math.ceil(total_records / page_size) if total_records else 0

    notifications = db.scalars(
        query
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(notifications),
        "has_next": page < total_pages,
        "has_previous": page > 1 and total_records > 0,
        "data": notifications,
    }


def mark_notification_as_read(
    db: Session,
    notification_id: int,
) -> Notification | None:
    notification = get_notification(db, notification_id)

    if notification is None:
        return None

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(notification)

    return notification


def mark_all_notifications_as_read(
    db: Session,
) -> int:
    notifications = db.scalars(
        select(Notification).where(Notification.is_read.is_(False))
    ).all()

    if not notifications:
        return 0

    read_at = datetime.now(timezone.utc)

    for notification in notifications:
        notification.is_read = True
        notification.read_at = read_at

    db.commit()

    return len(notifications)
