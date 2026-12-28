
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.models.driver import Driver
from app.models.hos_event import HOSEvent
from app.schemas.hos_timeline import TimelineResponse
from app.services.timeline_service import (
    reconstruct_timeline,
    validate_timeline_data,
)


TIMELINE_READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)

router = APIRouter(prefix="/hos", tags=["HOS Timeline"])


@router.get(
    "/timeline/{driver_id}",
    response_model=TimelineResponse,
    dependencies=[
        Depends(
            require_driver_access(*TIMELINE_READ_ROLES)
        )
    ],
)
def get_driver_timeline(
    driver_id: int,
    as_of: datetime = Query(
        ...,
        description="Timezone-aware timestamp defining the end of the audit window.",
    ),
    db: Session = Depends(get_db),
):
    # Validate audit endpoint timezone
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise HTTPException(
            status_code=422,
            detail="as_of must include timezone information.",
        )

    # Retrieve driver
    driver = db.get(Driver, driver_id)

    if not driver:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    # Retrieve all driver events, including future events
    statement = (
        select(HOSEvent)
        .where(HOSEvent.driver_id == driver_id)
        .order_by(HOSEvent.event_time, HOSEvent.id)
    )

    events = db.scalars(statement).all()

    # Normalize audit endpoint to UTC
    as_of_utc = as_of.astimezone(timezone.utc)

    # Exclude future events from interval reconstruction
    eligible_events = [
        event
        for event in events
        if event.event_time.astimezone(timezone.utc) <= as_of_utc
    ]

    # Reconstruct duty-status intervals
    intervals = reconstruct_timeline(
        eligible_events,
        as_of_utc,
    )

    # Validate event quality
    warnings = validate_timeline_data(
        events,
        as_of_utc,
    )

    # Add source-history limitations
    warnings.extend([
        "Source history completeness has not been verified.",
        "No declared coverage start or source completeness watermark is available.",
        "Compliance conclusions must not be treated as verified.",
    ])

    return TimelineResponse(
        driver_id=driver.id,
        driver_code=driver.driver_code,
        timezone=driver.timezone,
        as_of=as_of_utc,
        total_events=len(eligible_events),
        total_intervals=len(intervals),
        is_complete=False,
        data_quality_warnings=warnings,
        intervals=intervals,
    )
