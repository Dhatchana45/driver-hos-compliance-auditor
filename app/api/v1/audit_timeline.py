
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.models.audit import Audit
from app.models.driver import Driver
from app.schemas.audit_timeline import AuditTimelineResponse
from app.services.audit_timeline_service import (
    build_audit_timeline_events,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/hos",
    tags=["HOS Audit Timeline"],
)


@router.get(
    "/drivers/{driver_id}/audit-timeline",
    response_model=AuditTimelineResponse,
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
def get_driver_audit_timeline(
    driver_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    start_date: datetime | None = Query(
        None,
        description="Include timeline events on or after this timestamp.",
    ),
    end_date: datetime | None = Query(
        None,
        description="Include timeline events on or before this timestamp.",
    ),
    db: Session = Depends(get_db),
):
    """Retrieve a chronological, paginated driver audit timeline."""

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

    try:
        driver = db.get(Driver, driver_id)

        if driver is None:
            raise HTTPException(
                status_code=404,
                detail="Driver not found.",
            )

        statement = (
            select(Audit)
            .where(Audit.driver_id == driver_id)
            .options(
                selectinload(Audit.violations),
                selectinload(Audit.rule_evaluations),
            )
            .order_by(
                Audit.audit_ended_at.asc(),
                Audit.id.asc(),
            )
        )

        audits = db.scalars(statement).all()

        events, _ = build_audit_timeline_events(audits)

        if start_date:
            start_utc = start_date.astimezone(timezone.utc)
            events = [
                event
                for event in events
                if event["occurred_at"].astimezone(timezone.utc)
                >= start_utc
            ]

        if end_date:
            end_utc = end_date.astimezone(timezone.utc)
            events = [
                event
                for event in events
                if event["occurred_at"].astimezone(timezone.utc)
                <= end_utc
            ]

        filtered_audit_ids = {
            event["audit_id"]
            for event in events
        }

        filtered_audits = [
            audit
            for audit in audits
            if audit.id in filtered_audit_ids
        ]

        _, warnings = build_audit_timeline_events(
            filtered_audits
        )

    except HTTPException:
        raise

    except SQLAlchemyError:
        logger.exception(
            "Database error retrieving audit timeline for driver_id=%s",
            driver_id,
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve driver audit timeline.",
        )

    warnings.append(
        "Timeline completeness cannot be verified because "
        "source history completeness has not been independently established."
    )

    total_events = len(events)

    total_pages = (
        (total_events + page_size - 1) // page_size
        if total_events > 0
        else 0
    )

    offset = (page - 1) * page_size
    paginated_events = events[offset:offset + page_size]

    return AuditTimelineResponse(
        driver_id=driver.id,
        driver_code=driver.driver_code,
        total_events=total_events,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        returned_count=len(paginated_events),
        has_next=page < total_pages,
        has_previous=page > 1 and total_events > 0,
        is_complete=False,
        data_quality_warnings=sorted(set(warnings)),
        events=paginated_events,
    )
