
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.gps_device import GPSDevice
from app.models.gps_device_location import GPSDeviceLocation
from app.schemas.gps_device_location import GPSDeviceTelemetryCreate


def create_gps_device_location(
    db: Session,
    device: GPSDevice,
    payload: GPSDeviceTelemetryCreate,
) -> GPSDeviceLocation:
    # Confirm the device is still active at ingestion time.
    active_device = db.scalar(
        select(GPSDevice).where(
            GPSDevice.id == device.id,
            GPSDevice.is_active.is_(True),
        )
    )

    if active_device is None:
        raise ValueError("GPS device is inactive or unavailable.")

    location = GPSDeviceLocation(
        gps_device_id=active_device.id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy_meters=payload.accuracy_meters,
        speed_kmh=payload.speed_kmh,
        heading=payload.heading,
        network_type=payload.network_type,
        recorded_at=payload.recorded_at,
        received_at=datetime.now(timezone.utc),
    )

    db.add(location)
    db.commit()
    db.refresh(location)

    return location
