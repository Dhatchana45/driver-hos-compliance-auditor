
from math import ceil

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.carrier import Carrier
from app.models.driver import Driver


def create_carrier(db: Session, carrier_data):
    carrier = Carrier(**carrier_data.model_dump())

    db.add(carrier)

    try:
        db.commit()
        db.refresh(carrier)
    except IntegrityError:
        db.rollback()
        raise ValueError(
            "Carrier code or carrier name already exists."
        )

    return carrier


def get_carrier(db: Session, carrier_id: int):
    return db.scalar(
        select(Carrier).where(Carrier.id == carrier_id)
    )


def list_carriers(
    db: Session,
    search: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20,
):
    query = select(Carrier)

    if search:
        search_term = f"%{search.strip()}%"
        query = query.where(
            or_(
                Carrier.carrier_code.ilike(search_term),
                Carrier.carrier_name.ilike(search_term),
                Carrier.contact_person.ilike(search_term),
                Carrier.email.ilike(search_term),
            )
        )

    if is_active is not None:
        query = query.where(Carrier.is_active == is_active)

    total_records = db.scalar(
        select(func.count()).select_from(query.subquery())
    ) or 0

    total_pages = ceil(total_records / page_size) if total_records else 0

    carriers = db.scalars(
        query.order_by(Carrier.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(carriers),
        "has_next": page < total_pages,
        "has_previous": page > 1 and total_pages > 0,
        "data": carriers,
    }


def update_carrier(db: Session, carrier: Carrier, update_data):
    changes = update_data.model_dump(exclude_unset=True)

    if not changes:
        return carrier

    for field, value in changes.items():
        setattr(carrier, field, value)

    try:
        db.commit()
        db.refresh(carrier)
    except IntegrityError:
        db.rollback()
        raise ValueError(
            "Carrier name already exists."
        )

    return carrier


def update_carrier_status(
    db: Session,
    carrier: Carrier,
    is_active: bool,
):
    carrier.is_active = is_active

    db.commit()
    db.refresh(carrier)

    return carrier


def get_carrier_drivers(db: Session, carrier_id: int):
    return db.scalars(
        select(Driver)
        .where(Driver.carrier_id == carrier_id)
        .order_by(Driver.id)
    ).all()
