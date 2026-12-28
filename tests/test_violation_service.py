
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.services.violation_service import (
    get_driver_violations,
    get_violation_by_id,
)


def make_driver(driver_id=1):
    return SimpleNamespace(
        id=driver_id,
        driver_code="DRV-001",
        full_name="John Smith",
    )


def make_violation(
    violation_id=1,
    audit_id=35,
    driver_id=1,
):
    driver = make_driver(driver_id)

    audit = SimpleNamespace(
        id=audit_id,
        driver_id=driver_id,
        driver=driver,
        overall_status="INDETERMINATE",
        audit_ended_at=datetime(
            2026, 12, 10, 12, 0, tzinfo=timezone.utc
        ),
    )

    return SimpleNamespace(
        id=violation_id,
        audit_id=audit_id,
        rule_code="HOS_11_HOUR_DRIVING_LIMIT",
        title="11-hour driving limit exceeded",
        occurred_at=datetime(
            2026, 12, 10, 11, 30, tzinfo=timezone.utc
        ),
        limit_seconds=39600,
        observed_seconds=42000,
        description="Driving exceeded the permitted limit.",
        created_at=datetime(
            2026, 12, 11, 6, 42, tzinfo=timezone.utc
        ),
        audit=audit,
    )


def test_get_driver_violations_returns_records():
    driver = make_driver()
    violation = make_violation()

    db = MagicMock()

    driver_result = MagicMock()
    driver_result.scalar_one_or_none.return_value = driver

    count_result = MagicMock()
    count_result.scalar_one.return_value = 1

    violations_result = MagicMock()
    violations_result.unique.return_value = violations_result
    violations_result.scalars.return_value.all.return_value = [
        violation
    ]

    db.execute.side_effect = [
        driver_result,
        count_result,
        violations_result,
    ]

    result_driver, total, violations = get_driver_violations(
        db=db,
        driver_id=1,
    )

    assert result_driver.id == 1
    assert total == 1
    assert len(violations) == 1
    assert violations[0].id == 1


def test_get_driver_violations_returns_empty_for_unknown_driver():
    db = MagicMock()

    driver_result = MagicMock()
    driver_result.scalar_one_or_none.return_value = None

    db.execute.return_value = driver_result

    driver, total, violations = get_driver_violations(
        db=db,
        driver_id=999,
    )

    assert driver is None
    assert total == 0
    assert violations == []


def test_get_driver_violations_returns_empty_page():
    driver = make_driver()

    db = MagicMock()

    driver_result = MagicMock()
    driver_result.scalar_one_or_none.return_value = driver

    count_result = MagicMock()
    count_result.scalar_one.return_value = 1

    violations_result = MagicMock()
    violations_result.unique.return_value = violations_result
    violations_result.scalars.return_value.all.return_value = []

    db.execute.side_effect = [
        driver_result,
        count_result,
        violations_result,
    ]

    result_driver, total, violations = get_driver_violations(
        db=db,
        driver_id=1,
        page=2,
        page_size=1,
    )

    assert result_driver.id == 1
    assert total == 1
    assert violations == []


def test_get_violation_by_id_returns_matching_record():
    violation = make_violation()

    db = MagicMock()

    result = MagicMock()
    result.unique.return_value = result
    result.scalar_one_or_none.return_value = violation

    db.execute.return_value = result

    found = get_violation_by_id(
        db=db,
        driver_id=1,
        violation_id=1,
    )

    assert found is not None
    assert found.id == 1
    assert found.audit_id == 35


def test_get_violation_by_id_returns_none_when_not_found():
    db = MagicMock()

    result = MagicMock()
    result.unique.return_value = result
    result.scalar_one_or_none.return_value = None

    db.execute.return_value = result

    found = get_violation_by_id(
        db=db,
        driver_id=1,
        violation_id=999,
    )

    assert found is None
