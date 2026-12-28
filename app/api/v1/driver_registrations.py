
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.db.database import get_db
from app.models.user import User
from app.schemas.driver_registration import (
    DriverRegistrationCreate,
    DriverRegistrationListResponse,
    DriverRegistrationResponse,
    DriverRegistrationReview,
)
from app.services.driver_registration_service import (
    create_driver_registration,
    get_driver_registration,
    list_driver_registrations,
    review_driver_registration,
)


router = APIRouter(
    prefix="/driver-registrations",
    tags=["Driver Registration"],
)


# Public driver signup: authentication is not required.
@router.post(
    "/",
    response_model=DriverRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_driver(
    payload: DriverRegistrationCreate,
    db: Session = Depends(get_db),
):
    return create_driver_registration(db, payload)


# Only ADMIN can list registration applications.
@router.get(
    "/",
    response_model=DriverRegistrationListResponse,
)
def admin_list_driver_registrations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    registration_status: str | None = Query(
        default=None,
        pattern="^(PENDING|APPROVED|REJECTED)$",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    return list_driver_registrations(
        db=db,
        page=page,
        page_size=page_size,
        registration_status=registration_status,
    )


# Only ADMIN can view registration details.
@router.get(
    "/{registration_id}",
    response_model=DriverRegistrationResponse,
)
def admin_get_driver_registration(
    registration_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    return get_driver_registration(db, registration_id)


# Only ADMIN can approve or reject applications.
@router.patch(
    "/{registration_id}/review",
    response_model=DriverRegistrationResponse,
)
def admin_review_driver_registration(
    registration_id: int,
    payload: DriverRegistrationReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    return review_driver_registration(
        db=db,
        registration_id=registration_id,
        payload=payload,
        reviewer=current_user,
    )
