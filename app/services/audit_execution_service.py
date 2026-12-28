import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.driver import Driver
from app.models.hos_event import HOSEvent
from app.models.source_coverage import SourceCoverage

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


def execute_driver_audit(
    db: Session,
    driver_id: int,
    as_of: datetime,
) -> dict:
    """
    Execute and persist an HOS audit using the shared audit pipeline.

    The supplied timestamp defines the audit endpoint. It must be
    timezone-aware and is normalized to UTC.
    """

    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must include timezone information.")

    as_of_utc = as_of.astimezone(timezone.utc)

    driver = db.get(Driver, driver_id)

    if driver is None:
        raise ValueError("Driver not found.")

    if not driver.is_active:
        raise ValueError("Cannot audit an inactive driver.")

    event_statement = (
        select(HOSEvent)
        .where(HOSEvent.driver_id == driver_id)
        .order_by(HOSEvent.event_time, HOSEvent.id)
    )

    events = db.scalars(event_statement).all()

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

    coverage_assessment = assess_source_coverage(
        coverage_records=coverage_records,
        events=eligible_events,
        as_of=as_of_utc,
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
    audit_result["warnings"].append(coverage_assessment["reason"])
    audit_result["warnings"].append(
        "This audit is a decision-support result, not a certified ELD determination."
    )

    try:
        saved_audit = save_audit_result(
            db=db,
            audit_result=audit_result,
        )
    except Exception:
        logger.exception(
            "Failed to persist HOS audit for driver_id=%s",
            driver_id,
        )
        raise

    audit_result["audit_id"] = saved_audit.id

    return audit_result
