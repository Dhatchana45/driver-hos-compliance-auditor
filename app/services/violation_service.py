
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.audit import Audit
from app.models.driver import Driver
from app.models.violation import Violation


def get_driver_violations(
    db: Session,
    driver_id: int,
    page: int = 1,
    page_size: int = 10,
    rule_code: str | None = None,
    audit_id: int | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    driver = db.execute(
        select(Driver).where(Driver.id == driver_id)
    ).scalar_one_or_none()

    if driver is None:
        return None, 0, []

    statement = (
        select(Violation)
        .join(Audit, Violation.audit_id == Audit.id)
        .where(Audit.driver_id == driver_id)
    )

    if rule_code:
        statement = statement.where(
            Violation.rule_code == rule_code
        )

    if audit_id is not None:
        statement = statement.where(
            Violation.audit_id == audit_id
        )

    if start_date is not None:
        statement = statement.where(
            Violation.occurred_at >= start_date
        )

    if end_date is not None:
        statement = statement.where(
            Violation.occurred_at <= end_date
        )

    count_statement = select(func.count()).select_from(
        statement.order_by(None).subquery()
    )

    total = db.execute(count_statement).scalar_one()

    violations_statement = (
        statement
        .options(
            joinedload(Violation.audit).joinedload(Audit.driver)
        )
        .order_by(
            Violation.occurred_at.desc(),
            Violation.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    violations = (
        db.execute(violations_statement)
        .unique()
        .scalars()
        .all()
    )

    return driver, total, violations


def get_violation_by_id(
    db: Session,
    driver_id: int,
    violation_id: int,
):
    statement = (
        select(Violation)
        .join(Audit, Violation.audit_id == Audit.id)
        .options(
            joinedload(Violation.audit).joinedload(Audit.driver)
        )
        .where(
            Audit.driver_id == driver_id,
            Violation.id == violation_id,
        )
    )

    return db.execute(statement).unique().scalar_one_or_none()
