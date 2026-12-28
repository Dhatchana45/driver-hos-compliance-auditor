
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_schedule import AuditSchedule
from app.models.audit_schedule_execution import AuditScheduleExecution
from app.schemas.notification import NotificationCreate

from app.services.audit_execution_service import execute_driver_audit
from app.services.audit_schedule_recurrence_service import (
    calculate_next_due_at,
)
from app.services.notification_service import create_notification


logger = logging.getLogger(__name__)


def _create_notification_safely(
    db: Session,
    notification_data: NotificationCreate,
    context: str,
) -> None:
    """
    Create a notification without allowing notification errors
    to affect the scheduled audit execution.
    """
    try:
        create_notification(
            db=db,
            notification_data=notification_data,
        )
    except Exception:
        db.rollback()
        logger.exception(
            "Failed to create notification: %s",
            context,
        )


def run_due_audit_schedules(
    db: Session,
    now: datetime | None = None,
    batch_size: int = 20,
) -> list[dict]:
    if now is None:
        now = datetime.now(timezone.utc)

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must include timezone information.")

    if batch_size < 1:
        raise ValueError("batch_size must be greater than zero.")

    now = now.astimezone(timezone.utc)

    results = []
    processed_schedule_ids = set()

    for _ in range(batch_size):
        statement = (
            select(AuditSchedule)
            .where(
                AuditSchedule.is_active.is_(True),
                AuditSchedule.next_due_at <= now,
            )
            .order_by(
                AuditSchedule.next_due_at.asc(),
                AuditSchedule.id.asc(),
            )
            .limit(1)
            .with_for_update(skip_locked=True)
        )

        if processed_schedule_ids:
            statement = statement.where(
                AuditSchedule.id.not_in(processed_schedule_ids)
            )

        schedule = db.scalars(statement).first()

        if schedule is None:
            break

        schedule_id = schedule.id
        processed_schedule_ids.add(schedule_id)

        driver_id = schedule.driver_id
        scheduled_for = schedule.next_due_at.astimezone(timezone.utc)

        if schedule.end_at is not None:
            end_at = schedule.end_at.astimezone(timezone.utc)

            if scheduled_for > end_at:
                schedule.is_active = False
                db.commit()
                continue

        try:
            next_due_at = calculate_next_due_at(
                current_due_at=scheduled_for,
                frequency=schedule.frequency,
            )
        except Exception:
            db.rollback()
            raise

        execution = AuditScheduleExecution(
            schedule_id=schedule_id,
            scheduled_for=scheduled_for,
            attempt_number=1,
            status="RUNNING",
            started_at=now,
        )

        schedule.last_run_at = now

        if (
            schedule.end_at is not None
            and next_due_at > schedule.end_at.astimezone(timezone.utc)
        ):
            schedule.is_active = False
        else:
            schedule.next_due_at = next_due_at

        db.add(execution)

        # Commit the claim before executing the audit.
        db.commit()
        db.refresh(execution)

        execution_id = execution.id

        try:
            audit_result = execute_driver_audit(
                db=db,
                driver_id=driver_id,
                as_of=scheduled_for,
            )

            execution = db.get(
                AuditScheduleExecution,
                execution_id,
            )
            schedule = db.get(AuditSchedule, schedule_id)

            if execution is None:
                raise RuntimeError(
                    "Execution record disappeared after audit."
                )

            execution.audit_id = audit_result["audit_id"]
            execution.status = "SUCCEEDED"
            execution.completed_at = datetime.now(timezone.utc)
            execution.error_message = None

            if schedule is not None:
                schedule.last_completed_at = execution.completed_at

            db.commit()

            # Success notification.
            _create_notification_safely(
                db=db,
                notification_data=NotificationCreate(
                    notification_type="SCHEDULED_AUDIT_SUCCEEDED",
                    severity="INFO",
                    title="Scheduled HOS audit completed",
                    message=(
                        f"Scheduled audit completed successfully. "
                        f"Schedule ID: {schedule_id}, "
                        f"Driver ID: {driver_id}, "
                        f"Audit ID: {audit_result['audit_id']}."
                    ),
                    driver_id=driver_id,
                    audit_id=audit_result["audit_id"],
                    schedule_id=schedule_id,
                ),
                context=f"success notification for schedule {schedule_id}",
            )

            # Violation notification, only when violations exist.
            total_violations = audit_result.get("total_violations", 0)

            if total_violations > 0:
                _create_notification_safely(
                    db=db,
                    notification_data=NotificationCreate(
                        notification_type="AUDIT_VIOLATION_DETECTED",
                        severity="WARNING",
                        title="HOS violations detected",
                        message=(
                            f"The scheduled HOS audit detected "
                            f"{total_violations} violation(s). "
                            f"Driver ID: {driver_id}, "
                            f"Audit ID: {audit_result['audit_id']}."
                        ),
                        driver_id=driver_id,
                        audit_id=audit_result["audit_id"],
                        schedule_id=schedule_id,
                    ),
                    context=f"violation notification for schedule {schedule_id}",
                )

            results.append({
                "schedule_id": schedule_id,
                "execution_id": execution_id,
                "audit_id": audit_result["audit_id"],
                "status": "SUCCEEDED",
            })

        except Exception as exc:
            logger.exception(
                "Scheduled audit failed: schedule_id=%s execution_id=%s",
                schedule_id,
                execution_id,
            )

            db.rollback()

            execution = db.get(
                AuditScheduleExecution,
                execution_id,
            )

            if execution is not None:
                execution.status = "FAILED"
                execution.completed_at = datetime.now(timezone.utc)
                execution.error_message = str(exc)[:4000]
                db.commit()

            # Failure notification is isolated from execution handling.
            _create_notification_safely(
                db=db,
                notification_data=NotificationCreate(
                    notification_type="SCHEDULED_AUDIT_FAILED",
                    severity="ERROR",
                    title="Scheduled HOS audit failed",
                    message=(
                        f"Scheduled audit failed. "
                        f"Schedule ID: {schedule_id}, "
                        f"Driver ID: {driver_id}. "
                        f"Reason: {str(exc)[:1000]}"
                    ),
                    driver_id=driver_id,
                    schedule_id=schedule_id,
                ),
                context=f"failure notification for schedule {schedule_id}",
            )

            results.append({
                "schedule_id": schedule_id,
                "execution_id": execution_id,
                "audit_id": None,
                "status": "FAILED",
                "error_message": str(exc)[:4000],
            })

    return results
