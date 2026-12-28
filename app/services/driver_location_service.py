from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.driver import Driver
from app.models.driver_location import DriverLocation
from app.schemas.driver_location import DriverLocationCreate


def create_driver_location(
    db: Session,
    driver_id: int,
    payload: DriverLocationCreate,
) -> DriverLocation:
    driver = db.get(Driver, driver_id)

    if not driver or not driver.is_active:
        raise ValueError("Active driver not found.")

    location = DriverLocation(
        driver_id=driver_id,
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


def list_driver_locations(
    db: Session,
    driver_id: int,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: int = 100,
) -> tuple[int, list[DriverLocation]]:
    query = select(DriverLocation).where(
        DriverLocation.driver_id == driver_id
    )

    if start_time:
        query = query.where(
            DriverLocation.recorded_at >= start_time
        )

    if end_time:
        query = query.where(
            DriverLocation.recorded_at <= end_time
        )

    count_query = select(DriverLocation.id).where(
        DriverLocation.driver_id == driver_id
    )

    if start_time:
        count_query = count_query.where(
            DriverLocation.recorded_at >= start_time
        )

    if end_time:
        count_query = count_query.where(
            DriverLocation.recorded_at <= end_time
        )

    total = len(db.scalars(count_query).all())

    query = (
        query
        .order_by(DriverLocation.recorded_at.desc())
        .limit(limit)
    )

    locations = list(db.scalars(query).all())

    return total, locations