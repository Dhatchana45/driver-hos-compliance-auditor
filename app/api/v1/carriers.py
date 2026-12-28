
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.db.database import get_db
from app.schemas.carrier import (
    CarrierCreate,
    CarrierListResponse,
    CarrierResponse,
    CarrierStatusUpdate,
    CarrierUpdate,
)
from app.schemas.driver import DriverResponse
from app.services.carrier_service import (
    create_carrier,
    get_carrier,
    get_carrier_drivers,
    list_carriers,
    update_carrier,
    update_carrier_status,
)


router = APIRouter(
    prefix="/carriers",
    tags=["Carrier Management"],
)


# ADMIN and COMPLIANCE_MANAGER can create carriers.
@router.post(
    "/",
    response_model=CarrierResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def create_carrier_endpoint(
    carrier_data: CarrierCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_carrier(db, carrier_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


# All staff roles can view carriers.
@router.get(
    "/",
    response_model=CarrierListResponse,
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
def list_carriers_endpoint(
    search: str | None = Query(default=None, max_length=150),
    is_active: bool | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return list_carriers(
        db=db,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size,
    )


# All staff roles can view individual carrier details.
@router.get(
    "/{carrier_id}",
    response_model=CarrierResponse,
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
def get_carrier_endpoint(
    carrier_id: int,
    db: Session = Depends(get_db),
):
    carrier = get_carrier(db, carrier_id)

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found.",
        )

    return carrier


# Only ADMIN and COMPLIANCE_MANAGER can update carriers.
@router.patch(
    "/{carrier_id}",
    response_model=CarrierResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def update_carrier_endpoint(
    carrier_id: int,
    update_data: CarrierUpdate,
    db: Session = Depends(get_db),
):
    carrier = get_carrier(db, carrier_id)

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found.",
        )

    try:
        return update_carrier(db, carrier, update_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


# Only ADMIN and COMPLIANCE_MANAGER can change carrier status.
@router.patch(
    "/{carrier_id}/status",
    response_model=CarrierResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def update_carrier_status_endpoint(
    carrier_id: int,
    status_data: CarrierStatusUpdate,
    db: Session = Depends(get_db),
):
    carrier = get_carrier(db, carrier_id)

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found.",
        )

    return update_carrier_status(
        db,
        carrier,
        status_data.is_active,
    )


# All staff roles can view drivers belonging to a carrier.
@router.get(
    "/{carrier_id}/drivers",
    response_model=list[DriverResponse],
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
def get_carrier_drivers_endpoint(
    carrier_id: int,
    db: Session = Depends(get_db),
):
    carrier = get_carrier(db, carrier_id)

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found.",
        )

    return get_carrier_drivers(db, carrier_id)
