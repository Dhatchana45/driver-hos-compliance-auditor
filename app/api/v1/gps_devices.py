
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.db.database import get_db
from app.schemas.gps_device import (
    GPSDeviceCreate,
    GPSDeviceListResponse,
    GPSDeviceProvisionResponse,
    GPSDeviceResponse,
    GPSDeviceStatusUpdate,
    GPSDeviceUpdate,
)
from app.services.gps_device_service import (
    create_gps_device,
    get_gps_device,
    list_gps_devices,
    update_gps_device,
    update_gps_device_status,
)


router = APIRouter(
    prefix="/gps-devices",
    tags=["GPS Device Management"],
)


@router.post(
    "/",
    response_model=GPSDeviceProvisionResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def create_gps_device_endpoint(
    device_data: GPSDeviceCreate,
    db: Session = Depends(get_db),
):
    try:
        device, raw_token = create_gps_device(db, device_data)

        response = GPSDeviceResponse.model_validate(device).model_dump()
        response["device_token"] = raw_token

        return response

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.get(
    "/",
    response_model=GPSDeviceListResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
                "VIEWER",
            )
        )
    ],
)
def list_gps_devices_endpoint(
    search: str | None = Query(default=None, max_length=150),
    is_active: bool | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return list_gps_devices(
        db=db,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{device_id}",
    response_model=GPSDeviceResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
                "VIEWER",
            )
        )
    ],
)
def get_gps_device_endpoint(
    device_id: int,
    db: Session = Depends(get_db),
):
    device = get_gps_device(db, device_id)

    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="GPS device not found.",
        )

    return device


@router.patch(
    "/{device_id}",
    response_model=GPSDeviceResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def update_gps_device_endpoint(
    device_id: int,
    update_data: GPSDeviceUpdate,
    db: Session = Depends(get_db),
):
    device = get_gps_device(db, device_id)

    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="GPS device not found.",
        )

    try:
        return update_gps_device(db, device, update_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.patch(
    "/{device_id}/status",
    response_model=GPSDeviceResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def update_gps_device_status_endpoint(
    device_id: int,
    status_data: GPSDeviceStatusUpdate,
    db: Session = Depends(get_db),
):
    device = get_gps_device(db, device_id)

    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="GPS device not found.",
        )

    return update_gps_device_status(
        db,
        device,
        status_data.is_active,
    )
