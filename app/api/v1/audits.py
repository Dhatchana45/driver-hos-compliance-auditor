
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.db.database import get_db
from app.models.driver import Driver
from app.models.hos_event import HOSEvent
from app.models.source_coverage import SourceCoverage
from app.schemas.audit import AuditResponse

from app.services.timeline_service import (
    reconstruct_timeline,
    validate_timeline_data,
)
from app.services.audit_service import evaluate_driver_hos
from app.services.coverage_assessment_service import (
    assess_source_coverage,
)
from app.services.audit_persistence_service import save_audit_result


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/hos",
    tags=["HOS Audit"],
)


@router.post(
    "/audit/{driver_id}",
    response_model=AuditResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
            )
        )
    ],
)
def audit_driver_hos(
    driver_id: int,
    as_of: datetime = Query(
        ...,
        description="Timezone-aware timestamp defining the audit endpoint.",
    ),
    db: Session = Depends(get_db),
):
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise HTTPException(
            status_code=422,
            detail="as_of must include timezone information.",
        )

    as_of_utc = as_of.astimezone(timezone.utc)

    driver = db.get(Driver, driver_id)

    if driver is None:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    if not driver.is_active:
        raise HTTPException(
            status_code=400,
            detail="Cannot audit an inactive driver.",
        )

    statement = (
        select(HOSEvent)
        .where(HOSEvent.driver_id == driver_id)
        .order_by(
            HOSEvent.event_time,
            HOSEvent.id,
        )
    )

    events = db.scalars(statement).all()

    eligible_events = [
        event
        for event in events
        if event.event_time.astimezone(timezone.utc) <= as_of_utc
    ]

    coverage_statement = (
        select(SourceCoverage)
        .where(SourceCoverage.driver_id == driver_id)
        .order_by(SourceCoverage.id)
    )

    coverage_records = db.scalars(coverage_statement).all()

    try:
        coverage_assessment = assess_source_coverage(
            coverage_records=coverage_records,
            events=eligible_events,
            as_of=as_of_utc,
        )
    except ValueError as exc:
        logger.exception(
            "Invalid source coverage data for driver_id=%s",
            driver_id,
        )
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    history_complete = coverage_assessment["history_complete"]

    intervals = reconstruct_timeline(
        eligible_events,
        as_of_utc,
    )

    timeline_warnings = validate_timeline_data(
        eligible_events,
        as_of_utc,
    )

    audit_result = evaluate_driver_hos(
        driver=driver,
        intervals=intervals,
        as_of=as_of_utc,
        history_complete=history_complete,
    )

    audit_result["coverage_status"] = (
        coverage_assessment["coverage_status"]
    )
    audit_result["coverage_verified"] = (
        coverage_assessment["coverage_verified"]
    )
    audit_result["history_complete"] = history_complete

    audit_result["warnings"].extend(timeline_warnings)

    audit_result["warnings"].append(
        coverage_assessment["reason"]
    )

    audit_result["warnings"].append(
        "This audit is a decision-support result, not a certified ELD determination."
    )

    try:
        saved_audit = save_audit_result(
            db=db,
            audit_result=audit_result,
        )

    except (SQLAlchemyError, ValueError):
        logger.exception(
            "Failed to persist HOS audit for driver_id=%s",
            driver_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to save audit results.",
        )

    except Exception:
        logger.exception(
            "Unexpected error while saving HOS audit for driver_id=%s",
            driver_id,
        )

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while saving the audit.",
        )

    audit_result["audit_id"] = saved_audit.id

    return audit_result
