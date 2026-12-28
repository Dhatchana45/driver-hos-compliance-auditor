
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.db.database import get_db
from app.schemas.audit_schedule import (
    AuditScheduleCreate,
    AuditScheduleListResponse,
    AuditScheduleResponse,
    AuditScheduleStatusUpdate,
    AuditScheduleUpdate,
)
from app.schemas.audit_schedule_execution import (
    AuditScheduleExecutionListResponse,
)
from app.services.audit_schedule_service import (
    create_audit_schedule,
    delete_audit_schedule,
    get_audit_schedule,
    list_audit_schedules,
    update_audit_schedule,
    update_audit_schedule_status,
)
from app.services.audit_schedule_execution_service import (
    list_schedule_executions,
)

router = APIRouter(
    prefix="/audit-schedules",
    tags=["Audit Scheduling"],
)


@router.post(
    "/",
    response_model=AuditScheduleResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def create_audit_schedule_endpoint(
    payload: AuditScheduleCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_audit_schedule(db, payload)
    except ValueError as exc:
        message = str(exc)
        code = (
            status.HTTP_404_NOT_FOUND
            if message == "Driver not found."
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=code, detail=message)


@router.get(
    "/",
    response_model=AuditScheduleListResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN", "COMPLIANCE_MANAGER", "AUDITOR", "VIEWER"
            )
        )
    ],
)
def list_audit_schedules_endpoint(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    driver_id: int | None = Query(None, gt=0),
    frequency: Literal["DAILY", "WEEKLY", "MONTHLY"] | None = None,
    is_active: bool | None = None,
    due_only: bool = False,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    return list_audit_schedules(
        db=db,
        page=page,
        page_size=page_size,
        driver_id=driver_id,
        frequency=frequency,
        is_active=is_active,
        due_only=due_only,
        search=search,
    )


@router.get(
    "/{schedule_id}",
    response_model=AuditScheduleResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN", "COMPLIANCE_MANAGER", "AUDITOR", "VIEWER"
            )
        )
    ],
)
def get_audit_schedule_endpoint(
    schedule_id: int,
    db: Session = Depends(get_db),
):
    schedule = get_audit_schedule(db, schedule_id)

    if schedule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit schedule not found.",
        )

    return schedule


@router.patch(
    "/{schedule_id}",
    response_model=AuditScheduleResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def update_audit_schedule_endpoint(
    schedule_id: int,
    payload: AuditScheduleUpdate,
    db: Session = Depends(get_db),
):
    try:
        schedule = update_audit_schedule(
            db,
            schedule_id,
            payload,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if schedule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit schedule not found.",
        )

    return schedule


@router.patch(
    "/{schedule_id}/status",
    response_model=AuditScheduleResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def update_audit_schedule_status_endpoint(
    schedule_id: int,
    payload: AuditScheduleStatusUpdate,
    db: Session = Depends(get_db),
):
    schedule = update_audit_schedule_status(
        db,
        schedule_id,
        payload,
    )

    if schedule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit schedule not found.",
        )

    return schedule


@router.delete(
    "/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[
        Depends(require_roles("ADMIN"))
    ],
)
def delete_audit_schedule_endpoint(
    schedule_id: int,
    db: Session = Depends(get_db),
):
    deleted = delete_audit_schedule(db, schedule_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit schedule not found.",
        )

    return None


@router.get(
    "/{schedule_id}/executions",
    response_model=AuditScheduleExecutionListResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN", "COMPLIANCE_MANAGER", "AUDITOR"
            )
        )
    ],
)
def list_audit_schedule_executions_endpoint(
    schedule_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    result = list_schedule_executions(
        db=db,
        schedule_id=schedule_id,
        page=page,
        page_size=page_size,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit schedule not found.",
        )

    return result
