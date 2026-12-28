
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.gps_device_dependencies import (
    get_authenticated_gps_device,
)
from app.db.database import get_db
from app.models.gps_device import GPSDevice
from app.schemas.gps_device_location import (
    GPSDeviceTelemetryCreate,
    GPSDeviceTelemetryResponse,
)
from app.services.gps_device_location_service import (
    create_gps_device_location,
)


router = APIRouter(
    prefix="/gps-tracking",
    tags=["GPS Tracker Telemetry"],
)


@router.post(
    "/ingest",
    response_model=GPSDeviceTelemetryResponse,
    status_code=status.HTTP_201_CREATED,
)
def ingest_gps_telemetry(
    payload: GPSDeviceTelemetryCreate,
    device: GPSDevice = Depends(get_authenticated_gps_device),
    db: Session = Depends(get_db),
):
    try:
        return create_gps_device_location(
            db=db,
            device=device,
            payload=payload,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )
