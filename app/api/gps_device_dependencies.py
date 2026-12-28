
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.gps_device import GPSDevice
from app.services.gps_device_service import authenticate_gps_device


gps_device_token_header = APIKeyHeader(
    name="X-Device-Token",
    auto_error=False,
)


def get_authenticated_gps_device(
    device_token: str | None = Depends(gps_device_token_header),
    db: Session = Depends(get_db),
) -> GPSDevice:
    if not device_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="GPS device token is required.",
        )

    device = authenticate_gps_device(db, device_token)

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive GPS device credentials.",
        )

    return device
