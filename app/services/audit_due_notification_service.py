
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.audit_schedule import AuditSchedule
from app.models.notification import Notification
from app.schemas.notification import NotificationCreate
from app.services.notification_service import create_notification


logger = logging.getLogger(__name__)

DUE_SOON_WINDOW_HOURS = 24


def create_due_soon_notifications(
    db: Session,
    now: datetime | None = None,
) -> int:
    """
    Create one notification for each active schedule due within 24 hours.

    Existing notifications for the same schedule and due occurrence
    prevent duplicate alerts, regardless of read status.
    """

    if now is None:
        now = datetime.now(timezone.utc)

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must include timezone information.")

    now = now.astimezone(timezone.utc)
    cutoff = now + timedelta(hours=DUE_SOON_WINDOW_HOURS)

    statement = (
        select(AuditSchedule)
        .where(
            AuditSchedule.is_active.is_(True),
            AuditSchedule.next_due_at > now,
            AuditSchedule.next_due_at <= cutoff,
            or_(
                AuditSchedule.end_at.is_(None),
                AuditSchedule.next_due_at <= AuditSchedule.end_at,
            ),
        )
        .order_by(AuditSchedule.next_due_at, AuditSchedule.id)
    )

    schedules = db.scalars(statement).all()
    created_count = 0

    for schedule in schedules:
        due_at = schedule.next_due_at.astimezone(timezone.utc)

        occurrence = due_at.isoformat()

        message = (
            f"Scheduled HOS audit is due within "
            f"{DUE_SOON_WINDOW_HOURS} hours. "
            f"Schedule: {schedule.schedule_name}. "
            f"Due at: {occurrence}. "
            f"Driver ID: {schedule.driver_id}."
        )

        existing = db.scalar(
            select(Notification.id).where(
                Notification.notification_type == "AUDIT_DUE_SOON",
                Notification.schedule_id == schedule.id,
                Notification.message == message,
            ).limit(1)
        )

        if existing is not None:
            continue

        notification_data = NotificationCreate(
            notification_type="AUDIT_DUE_SOON",
            severity="WARNING",
            title="Scheduled HOS audit due soon",
            message=message,
            driver_id=schedule.driver_id,
            schedule_id=schedule.id,
        )

        try:
            create_notification(
                db=db,
                notification_data=notification_data,
            )
            created_count += 1

        except Exception:
            db.rollback()
            logger.exception(
                "Failed to create due-soon notification "
                "for schedule_id=%s",
                schedule.id,
            )

    return created_count
