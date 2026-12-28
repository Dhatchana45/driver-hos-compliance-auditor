
import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit_schedule import AuditSchedule
from app.models.audit_schedule_execution import AuditScheduleExecution


def list_schedule_executions(
    db: Session,
    schedule_id: int,
    page: int = 1,
    page_size: int = 20,
):
    schedule = db.get(AuditSchedule, schedule_id)

    if schedule is None:
        return None

    base_statement = select(AuditScheduleExecution).where(
        AuditScheduleExecution.schedule_id == schedule_id
    )

    count_statement = select(func.count()).select_from(
        base_statement.subquery()
    )
    total_records = db.scalar(count_statement) or 0

    total_pages = math.ceil(total_records / page_size) if total_records else 0

    statement = (
        base_statement
        .order_by(
            AuditScheduleExecution.started_at.desc(),
            AuditScheduleExecution.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    executions = db.scalars(statement).all()

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(executions),
        "has_next": page < total_pages,
        "has_previous": page > 1 and total_pages > 0,
        "data": executions,
    }
