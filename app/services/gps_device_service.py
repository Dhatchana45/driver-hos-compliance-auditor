
import hashlib
import secrets
from datetime import datetime, timezone
from math import ceil

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.gps_device import GPSDevice


def hash_device_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_gps_device(db: Session, device_data):
    # The raw token is generated once and never stored in the database.
    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_device_token(raw_token)

    device = GPSDevice(
        **device_data.model_dump(),
        device_token_hash=token_hash,
    )

    db.add(device)

    try:
        db.commit()
        db.refresh(device)
    except IntegrityError:
        db.rollback()
        raise ValueError(
            "A GPS device with this IMEI or device identifier already exists."
        )

    return device, raw_token


def get_gps_device(db: Session, device_id: int):
    return db.scalar(
        select(GPSDevice).where(GPSDevice.id == device_id)
    )


def list_gps_devices(
    db: Session,
    search: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20,
):
    query = select(GPSDevice)

    if search:
        search_term = f"%{search.strip()}%"
        query = query.where(
            or_(
                GPSDevice.device_name.ilike(search_term),
                GPSDevice.device_identifier.ilike(search_term),
                GPSDevice.manufacturer.ilike(search_term),
                GPSDevice.model.ilike(search_term),
                GPSDevice.vehicle_number.ilike(search_term),
            )
        )

    if is_active is not None:
        query = query.where(GPSDevice.is_active == is_active)

    total_records = db.scalar(
        select(func.count()).select_from(query.subquery())
    ) or 0

    total_pages = ceil(total_records / page_size) if total_records else 0

    devices = db.scalars(
        query.order_by(GPSDevice.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(devices),
        "has_next": page < total_pages,
        "has_previous": page > 1 and total_pages > 0,
        "data": devices,
    }


def update_gps_device(db: Session, device: GPSDevice, update_data):
    changes = update_data.model_dump(exclude_unset=True)

    if not changes:
        return device

    for field, value in changes.items():
        setattr(device, field, value)

    try:
        db.commit()
        db.refresh(device)
    except IntegrityError:
        db.rollback()
        raise ValueError(
            "A GPS device with this identifier already exists."
        )

    return device


def update_gps_device_status(
    db: Session,
    device: GPSDevice,
    is_active: bool,
):
    device.is_active = is_active

    db.commit()
    db.refresh(device)

    return device


def authenticate_gps_device(db: Session, raw_token: str):
    if not raw_token:
        return None

    token_hash = hash_device_token(raw_token)

    device = db.scalar(
        select(GPSDevice).where(
            GPSDevice.device_token_hash == token_hash,
            GPSDevice.is_active.is_(True),
        )
    )

    if device is None:
        return None

    device.last_seen_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(device)
    except Exception:
        db.rollback()
        raise

    return device
