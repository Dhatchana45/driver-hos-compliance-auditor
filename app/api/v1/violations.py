
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.schemas.violation import (
    ViolationDetailResponse,
    ViolationListResponse,
    ViolationResponse,
)
from app.services.violation_service import (
    get_driver_violations,
    get_violation_by_id,
)

router = APIRouter(tags=["Violation Management"])

VIOLATION_READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)


@router.get(
    "/hos/violations/{driver_id}",
    response_model=ViolationListResponse,
    dependencies=[
        Depends(require_driver_access(*VIOLATION_READ_ROLES))
    ],
)
def list_driver_violations(
    driver_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    rule_code: str | None = Query(None, min_length=1),
    audit_id: int | None = Query(None, gt=0),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    db: Session = Depends(get_db),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date.",
        )

    if start_date and start_date.tzinfo is None:
        raise HTTPException(
            status_code=400,
            detail="start_date must include a timezone.",
        )

    if end_date and end_date.tzinfo is None:
        raise HTTPException(
            status_code=400,
            detail="end_date must include a timezone.",
        )

    if start_date:
        start_date = start_date.astimezone(timezone.utc)

    if end_date:
        end_date = end_date.astimezone(timezone.utc)

    driver, total, violations = get_driver_violations(
        db=db,
        driver_id=driver_id,
        page=page,
        page_size=page_size,
        rule_code=rule_code,
        audit_id=audit_id,
        start_date=start_date,
        end_date=end_date,
    )

    if driver is None:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    results = []

    for violation in violations:
        audit = violation.audit

        results.append(
            ViolationResponse(
                violation_id=violation.id,
                audit_id=violation.audit_id,
                driver_id=driver.id,
                driver_code=driver.driver_code,
                rule_code=violation.rule_code,
                title=violation.title,
                occurred_at=violation.occurred_at,
                limit_seconds=violation.limit_seconds,
                observed_seconds=violation.observed_seconds,
                description=violation.description,
                audit_status=audit.overall_status,
                audit_ended_at=audit.audit_ended_at,
                created_at=violation.created_at,
            )
        )

    return ViolationListResponse(
        driver_id=driver.id,
        driver_code=driver.driver_code,
        total_violations=total,
        page=page,
        page_size=page_size,
        violations=results,
    )


@router.get(
    "/hos/violations/{driver_id}/{violation_id}",
    response_model=ViolationDetailResponse,
    dependencies=[
        Depends(require_driver_access(*VIOLATION_READ_ROLES))
    ],
)
def get_driver_violation_detail(
    driver_id: int,
    violation_id: int,
    db: Session = Depends(get_db),
):
    violation = get_violation_by_id(
        db=db,
        driver_id=driver_id,
        violation_id=violation_id,
    )

    if violation is None:
        raise HTTPException(
            status_code=404,
            detail="Violation not found for this driver.",
        )

    audit = violation.audit
    driver = audit.driver

    return ViolationDetailResponse(
        violation_id=violation.id,
        audit_id=violation.audit_id,
        driver_id=driver.id,
        driver_code=driver.driver_code,
        rule_code=violation.rule_code,
        title=violation.title,
        occurred_at=violation.occurred_at,
        limit_seconds=violation.limit_seconds,
        observed_seconds=violation.observed_seconds,
        description=violation.description,
        audit_status=audit.overall_status,
        audit_ended_at=audit.audit_ended_at,
        created_at=violation.created_at,
    )
