
from math import ceil
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import (
    require_driver_access,
    require_roles,
)
from app.db.database import get_db
from app.models.driver import Driver
from app.schemas.driver import (
    DriverCreate,
    DriverResponse,
    DriverUpdate,
)


router = APIRouter(prefix="/drivers", tags=["Drivers"])


@router.post(
    "/",
    response_model=DriverResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def create_driver(
    payload: DriverCreate,
    db: Session = Depends(get_db),
):
    try:
        ZoneInfo(payload.timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(
            status_code=422,
            detail="Invalid IANA timezone.",
        )

    existing = db.scalar(
        select(Driver).where(
            Driver.driver_code == payload.driver_code
        )
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Driver code already exists.",
        )

    driver = Driver(**payload.model_dump())

    try:
        db.add(driver)
        db.commit()
        db.refresh(driver)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Driver code already exists.",
        )

    return driver


@router.get(
    "/",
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
def list_drivers(
    search: str | None = Query(default=None, min_length=1),
    carrier_name: str | None = Query(default=None),
    cycle_type: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    if cycle_type is not None and cycle_type not in {"60_7", "70_8"}:
        raise HTTPException(
            status_code=422,
            detail="cycle_type must be either 60_7 or 70_8.",
        )

    filters = []

    if search:
        search_term = f"%{search.strip()}%"
        filters.append(
            or_(
                Driver.driver_code.ilike(search_term),
                Driver.full_name.ilike(search_term),
            )
        )

    if carrier_name:
        filters.append(
            Driver.carrier_name.ilike(
                f"%{carrier_name.strip()}%"
            )
        )

    if cycle_type:
        filters.append(Driver.cycle_type == cycle_type)

    if is_active is not None:
        filters.append(Driver.is_active == is_active)

    count_statement = select(func.count(Driver.id))
    data_statement = select(Driver).order_by(Driver.id)

    if filters:
        count_statement = count_statement.where(*filters)
        data_statement = data_statement.where(*filters)

    total_records = db.scalar(count_statement) or 0
    total_pages = ceil(total_records / page_size) if total_records else 0

    offset = (page - 1) * page_size
    data_statement = data_statement.offset(offset).limit(page_size)

    drivers = db.scalars(data_statement).all()

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(drivers),
        "has_next": page < total_pages,
        "has_previous": page > 1 and total_pages > 0,
        "data": drivers,
    }


@router.get(
    "/{driver_id}",
    response_model=DriverResponse,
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
def get_driver(
    driver_id: int,
    db: Session = Depends(get_db),
):
    driver = db.get(Driver, driver_id)

    if not driver:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    return driver


@router.patch(
    "/{driver_id}",
    response_model=DriverResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def update_driver(
    driver_id: int,
    payload: DriverUpdate,
    db: Session = Depends(get_db),
):
    driver = db.get(Driver, driver_id)

    if driver is None:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=422,
            detail="At least one field must be provided.",
        )

    if "timezone" in update_data:
        try:
            ZoneInfo(update_data["timezone"])
        except (ZoneInfoNotFoundError, ValueError):
            raise HTTPException(
                status_code=422,
                detail="Invalid IANA timezone.",
            )

    if "driver_code" in update_data:
        existing = db.scalar(
            select(Driver).where(
                Driver.driver_code == update_data["driver_code"],
                Driver.id != driver_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Driver code already exists.",
            )

    for field, value in update_data.items():
        setattr(driver, field, value)

    try:
        db.commit()
        db.refresh(driver)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to update driver due to a conflicting value.",
        )

    return driver


@router.patch(
    "/{driver_id}/status",
    response_model=DriverResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))
    ],
)
def update_driver_status(
    driver_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
):
    driver = db.get(Driver, driver_id)

    if driver is None:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    driver.is_active = is_active

    try:
        db.commit()
        db.refresh(driver)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update driver status.",
        )

    return driver
