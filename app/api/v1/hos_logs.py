
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import (
    require_driver_access,
    require_roles,
)
from app.db.database import get_db
from app.models.driver import Driver
from app.models.hos_event import HOSEvent
from app.schemas.hos_event import (
    HOSEventBatchCreate,
    HOSEventBatchResponse,
    HOSEventResponse,
)


router = APIRouter(prefix="/hos", tags=["HOS Events"])


@router.post(
    "/events/ingest",
    response_model=HOSEventBatchResponse,
    status_code=201,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
            )
        )
    ],
)
def ingest_hos_events(
    payload: HOSEventBatchCreate,
    db: Session = Depends(get_db),
):
    driver = db.get(Driver, payload.driver_id)

    if not driver:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    if not driver.is_active:
        raise HTTPException(
            status_code=409,
            detail="Cannot ingest events for an inactive driver.",
        )

    received = len(payload.events)

    incoming_ids = [
        event.event_id for event in payload.events
    ]

    if len(incoming_ids) != len(set(incoming_ids)):
        raise HTTPException(
            status_code=422,
            detail="Duplicate event_id values found within the submitted batch.",
        )

    existing_ids = set(
        db.scalars(
            select(HOSEvent.event_id).where(
                HOSEvent.driver_id == payload.driver_id,
                HOSEvent.event_id.in_(incoming_ids),
            )
        ).all()
    )

    new_events = [
        HOSEvent(
            driver_id=payload.driver_id,
            **event.model_dump(),
        )
        for event in payload.events
        if event.event_id not in existing_ids
    ]

    if new_events:
        db.add_all(new_events)
        db.commit()

    return HOSEventBatchResponse(
        driver_id=payload.driver_id,
        received=received,
        inserted=len(new_events),
        duplicates=received - len(new_events),
    )


@router.get(
    "/events/{driver_id}",
    response_model=list[HOSEventResponse],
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
def get_driver_hos_events(
    driver_id: int,
    db: Session = Depends(get_db),
):
    driver = db.get(Driver, driver_id)

    if not driver:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    statement = (
        select(HOSEvent)
        .where(HOSEvent.driver_id == driver_id)
        .order_by(HOSEvent.event_time, HOSEvent.id)
    )

    return db.scalars(statement).all()
