
from datetime import datetime, timezone
import math

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.audit_schedule import AuditSchedule
from app.models.driver import Driver
from app.schemas.audit_schedule import (
    AuditScheduleCreate,
    AuditScheduleUpdate,
    AuditScheduleStatusUpdate,
)


def create_audit_schedule(
    db: Session,
    payload: AuditScheduleCreate,
) -> AuditSchedule:
    driver = db.get(Driver, payload.driver_id)

    if driver is None:
        raise ValueError("Driver not found.")

    if not driver.is_active:
        raise ValueError("Cannot schedule audits for an inactive driver.")

    schedule = AuditSchedule(
        driver_id=payload.driver_id,
        schedule_name=payload.schedule_name,
        frequency=payload.frequency,
        start_at=payload.start_at,
        end_at=payload.end_at,
        next_due_at=payload.start_at,
        notes=payload.notes,
        is_active=True,
    )

    db.add(schedule)

    try:
        db.commit()
        db.refresh(schedule)
    except IntegrityError:
        db.rollback()
        raise ValueError("Unable to create audit schedule.")

    return schedule


def get_audit_schedule(
    db: Session,
    schedule_id: int,
) -> AuditSchedule | None:
    return db.get(AuditSchedule, schedule_id)


def list_audit_schedules(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    driver_id: int | None = None,
    frequency: str | None = None,
    is_active: bool | None = None,
    due_only: bool = False,
    search: str | None = None,
):
    if page < 1:
        raise ValueError("Page must be greater than zero.")

    if page_size < 1 or page_size > 100:
        raise ValueError("Page size must be between 1 and 100.")

    query = select(AuditSchedule)

    if driver_id is not None:
        query = query.where(AuditSchedule.driver_id == driver_id)

    if frequency:
        query = query.where(AuditSchedule.frequency == frequency)

    if is_active is not None:
        query = query.where(AuditSchedule.is_active == is_active)

    if due_only:
        now = datetime.now(timezone.utc)
        query = query.where(
            AuditSchedule.is_active.is_(True),
            AuditSchedule.next_due_at <= now,
        )

    if search:
        term = f"%{search.strip()}%"
        query = query.where(
            AuditSchedule.schedule_name.ilike(term)
        )

    total_records = db.scalar(
        select(func.count()).select_from(query.subquery())
    ) or 0

    total_pages = (
        math.ceil(total_records / page_size)
        if total_records
        else 0
    )

    records = db.scalars(
        query.order_by(
            AuditSchedule.next_due_at.asc(),
            AuditSchedule.id.asc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(records),
        "has_next": page < total_pages,
        "has_previous": page > 1 and total_pages > 0,
        "data": records,
    }


def update_audit_schedule(
    db: Session,
    schedule_id: int,
    payload: AuditScheduleUpdate,
) -> AuditSchedule | None:
    schedule = db.get(AuditSchedule, schedule_id)

    if schedule is None:
        return None

    updates = payload.model_dump(exclude_unset=True)

    effective_start = updates.get("start_at", schedule.start_at)
    effective_end = updates.get("end_at", schedule.end_at)

    if effective_end is not None and effective_end < effective_start:
        raise ValueError("End date cannot be earlier than start date.")

    for field, value in updates.items():
        setattr(schedule, field, value)

    if "start_at" in updates or "frequency" in updates:
        schedule.next_due_at = effective_start

    schedule.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(schedule)

    return schedule


def update_audit_schedule_status(
    db: Session,
    schedule_id: int,
    payload: AuditScheduleStatusUpdate,
) -> AuditSchedule | None:
    schedule = db.get(AuditSchedule, schedule_id)

    if schedule is None:
        return None

    schedule.is_active = payload.is_active
    schedule.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(schedule)

    return schedule


def delete_audit_schedule(
    db: Session,
    schedule_id: int,
) -> bool:
    schedule = db.get(AuditSchedule, schedule_id)

    if schedule is None:
        return False

    db.delete(schedule)
    db.commit()

    return True
