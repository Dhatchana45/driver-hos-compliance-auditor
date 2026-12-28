
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.models.audit import Audit
from app.models.driver import Driver
from app.schemas.audit import (
    AuditHistoryItem,
    AuditHistoryResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/hos",
    tags=["HOS Audit History"],
)

SORT_FIELDS = {
    "audit_ended_at": Audit.audit_ended_at,
    "created_at": Audit.created_at,
    "total_violations": Audit.total_violations,
}

@router.get(
    "/audits/{driver_id}",
    response_model=AuditHistoryResponse,
    dependencies=[
        Depends(
            require_driver_access(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
                "VIEWER",
            )
        )
    ],
)
def get_driver_audit_history(
    driver_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    start_date: datetime | None = Query(
        None,
        description="Filter audits ending on or after this timestamp.",
    ),
    end_date: datetime | None = Query(
        None,
        description="Filter audits ending on or before this timestamp.",
    ),
    overall_status: str | None = Query(
        None,
        pattern="^(COMPLIANT|VIOLATION|INDETERMINATE)$",
    ),
    coverage_status: str | None = Query(
        None,
        min_length=1,
        max_length=40,
    ),
    min_violations: int | None = Query(None, ge=0),
    max_violations: int | None = Query(None, ge=0),
    sort_by: str = Query(
        "audit_ended_at",
        pattern="^(audit_ended_at|created_at|total_violations)$",
    ),
    sort_order: str = Query(
        "desc",
        pattern="^(asc|desc)$",
    ),
    db: Session = Depends(get_db),
):
    """
    Retrieve filtered and paginated audit history.
    Drivers can access only their own audit history.
    """

    # 1. Validate date filters.
    if start_date and (
        start_date.tzinfo is None
        or start_date.utcoffset() is None
    ):
        raise HTTPException(
            status_code=422,
            detail="start_date must include timezone information.",
        )

    if end_date and (
        end_date.tzinfo is None
        or end_date.utcoffset() is None
    ):
        raise HTTPException(
            status_code=422,
            detail="end_date must include timezone information.",
        )

    if start_date and end_date:
        if start_date.astimezone(timezone.utc) > end_date.astimezone(
            timezone.utc
        ):
            raise HTTPException(
                status_code=422,
                detail="start_date cannot be later than end_date.",
            )

    if (
        min_violations is not None
        and max_violations is not None
        and min_violations > max_violations
    ):
        raise HTTPException(
            status_code=422,
            detail="min_violations cannot exceed max_violations.",
        )

    # 2. Retrieve driver and build filters.
    try:
        driver = db.get(Driver, driver_id)

        if driver is None:
            raise HTTPException(
                status_code=404,
                detail="Driver not found.",
            )

        filters = [
            Audit.driver_id == driver_id,
        ]

        if start_date:
            filters.append(
                Audit.audit_ended_at
                >= start_date.astimezone(timezone.utc)
            )

        if end_date:
            filters.append(
                Audit.audit_ended_at
                <= end_date.astimezone(timezone.utc)
            )

        if overall_status:
            filters.append(
                Audit.overall_status == overall_status
            )

        if coverage_status:
            filters.append(
                Audit.coverage_status == coverage_status
            )

        if min_violations is not None:
            filters.append(
                Audit.total_violations >= min_violations
            )

        if max_violations is not None:
            filters.append(
                Audit.total_violations <= max_violations
            )

        # 3. Count filtered audit records.
        count_statement = (
            select(func.count())
            .select_from(Audit)
            .where(*filters)
        )

        total_audits = db.scalar(count_statement) or 0

        # 4. Calculate pagination.
        offset = (page - 1) * page_size

        # 5. Apply configurable sorting.
        sort_column = SORT_FIELDS[sort_by]

        if sort_order == "asc":
            primary_sort = sort_column.asc()
        else:
            primary_sort = sort_column.desc()

        history_statement = (
            select(Audit)
            .where(*filters)
            .order_by(
                primary_sort,
                Audit.id.desc(),
            )
            .offset(offset)
            .limit(page_size)
        )

        audit_records = db.scalars(history_statement).all()

    except HTTPException:
        raise

    except SQLAlchemyError:
        logger.exception(
            "Database error retrieving audit history for driver_id=%s",
            driver_id,
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve audit history.",
        )

    # 6. Map database records to response schemas.
    audit_items = [
        AuditHistoryItem(
            audit_id=audit.id,
            driver_id=audit.driver_id,
            audit_started_at=audit.audit_started_at,
            audit_ended_at=audit.audit_ended_at,
            overall_status=audit.overall_status,
            total_rules_evaluated=audit.total_rules_evaluated,
            total_violations=audit.total_violations,
            coverage_status=audit.coverage_status,
            coverage_verified=audit.coverage_verified,
            history_complete=audit.history_complete,
            created_at=audit.created_at,
        )
        for audit in audit_records
    ]

    total_pages = (
        (total_audits + page_size - 1) // page_size
        if total_audits > 0
        else 0
    )

    returned_count = len(audit_items)

    return AuditHistoryResponse(
        driver_id=driver.id,
        driver_code=driver.driver_code,
        total_audits=total_audits,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        returned_count=returned_count,
        has_next=page < total_pages,
        has_previous=page > 1 and total_audits > 0,
        audits=audit_items,
    )