
from datetime import date, datetime, timezone
from math import ceil

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.carrier import Carrier
from app.models.driver import Driver
from app.models.driver_registration import DriverRegistration
from app.models.user import User
from app.schemas.driver_registration import (
    DriverRegistrationCreate,
    DriverRegistrationReview,
)


def create_driver_registration(
    db: Session,
    payload: DriverRegistrationCreate,
) -> DriverRegistration:
    email = str(payload.email).strip().lower()
    license_number = payload.driving_license_number.strip().upper()

    existing_user = db.query(User).filter(User.email == email).first()
    existing_registration = (
        db.query(DriverRegistration)
        .filter(DriverRegistration.email == email)
        .first()
    )

    if existing_user or existing_registration:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An application or account already exists with this email.",
        )

    existing_license = (
        db.query(DriverRegistration)
        .filter(
            DriverRegistration.driving_license_number == license_number
        )
        .first()
    )

    if existing_license:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An application already exists with this driving licence number.",
        )

    if payload.carrier_id is not None:
        carrier = (
            db.query(Carrier)
            .filter(
                Carrier.id == payload.carrier_id,
                Carrier.is_active.is_(True),
            )
            .first()
        )

        if not carrier:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Active carrier not found.",
            )

    registration = DriverRegistration(
        full_name=payload.full_name.strip(),
        email=email,
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        driving_license_number=license_number,
        license_expiry_date=payload.license_expiry_date,
        carrier_id=payload.carrier_id,
        cycle_type=payload.cycle_type,
        timezone=payload.timezone,
        status="PENDING",
    )

    try:
        db.add(registration)
        db.commit()
        db.refresh(registration)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An application with these details already exists.",
        )

    return registration


def list_driver_registrations(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    registration_status: str | None = None,
):
    query = db.query(DriverRegistration)

    if registration_status:
        query = query.filter(
            DriverRegistration.status == registration_status
        )

    total_records = query.count()
    total_pages = ceil(total_records / page_size) if total_records else 0

    registrations = (
        query.order_by(DriverRegistration.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(registrations),
        "has_next": page < total_pages,
        "has_previous": page > 1,
        "data": registrations,
    }


def get_driver_registration(
    db: Session,
    registration_id: int,
) -> DriverRegistration:
    registration = (
        db.query(DriverRegistration)
        .filter(DriverRegistration.id == registration_id)
        .first()
    )

    if not registration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver registration not found.",
        )

    return registration


def review_driver_registration(
    db: Session,
    registration_id: int,
    payload: DriverRegistrationReview,
    reviewer: User,
) -> DriverRegistration:
    registration = get_driver_registration(db, registration_id)

    if registration.status != "PENDING":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending registrations can be reviewed.",
        )

    try:
        if payload.status == "APPROVED":
            if registration.license_expiry_date < date.today():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot approve an application with an expired driving licence.",
                )

            existing_user = (
                db.query(User)
                .filter(User.email == registration.email)
                .first()
            )

            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A user account already exists with this email.",
                )

            carrier = None

            if registration.carrier_id is not None:
                carrier = (
                    db.query(Carrier)
                    .filter(Carrier.id == registration.carrier_id)
                    .first()
                )

                if not carrier or not carrier.is_active:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="The selected carrier is no longer active.",
                    )

            user = User(
                email=registration.email,
                full_name=registration.full_name,
                password_hash=registration.password_hash,
                role="DRIVER",
                is_active=True,
            )

            db.add(user)
            db.flush()

            driver = Driver(
                driver_code=f"TEMP-REG-{registration.id}",
                full_name=registration.full_name,
                carrier_name=(
                    carrier.carrier_name if carrier else "Unassigned"
                ),
                carrier_id=registration.carrier_id,
                cycle_type=registration.cycle_type,
                timezone=registration.timezone,
                is_active=True,
            )

            db.add(driver)
            db.flush()

            driver.driver_code = f"DRV-{driver.id:03d}"
            db.flush()

            registration.user_id = user.id
            registration.driver_id = driver.id
            registration.status = "APPROVED"
            registration.rejection_reason = None

        else:
            registration.status = "REJECTED"
            registration.rejection_reason = (
                payload.rejection_reason.strip()
            )

        registration.reviewed_by = reviewer.id
        registration.reviewed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(registration)

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not complete the review because of a conflicting record.",
        )

    return registration
