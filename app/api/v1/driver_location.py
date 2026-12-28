
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_driver,
    require_driver_access,
)
from app.db.database import get_db
from app.models.driver import Driver
from app.schemas.driver_location import (
    DriverLocationCreate,
    DriverLocationListResponse,
    DriverLocationResponse,
)
from app.services.driver_location_service import (
    create_driver_location,
    list_driver_locations,
)


router = APIRouter(
    prefix="/driver-locations",
    tags=["Driver GPS Tracking"],
)


@router.post(
    "/",
    response_model=DriverLocationResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_driver_location(
    payload: DriverLocationCreate,
    current_driver: Driver = Depends(get_current_driver),
    db: Session = Depends(get_db),
):
    try:
        return create_driver_location(
            db=db,
            driver_id=current_driver.id,
            payload=payload,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.get(
    "/{driver_id}",
    response_model=DriverLocationListResponse,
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
def get_driver_location_history(
    driver_id: int,
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    driver = db.get(Driver, driver_id)

    if driver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver not found.",
        )

    if start_time and end_time and start_time > end_time:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start_time must be earlier than or equal to end_time.",
        )

    total, locations = list_driver_locations(
        db=db,
        driver_id=driver_id,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
    )

    return {
        "total": total,
        "items": locations,
    }
