
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.api.v1.audit_history import get_driver_audit_history


def make_driver():
    return SimpleNamespace(
        id=1,
        driver_code="DRV-001",
    )


def make_audit():
    return SimpleNamespace(
        id=35,
        driver_id=1,
        audit_started_at=datetime(
            2026, 12, 9, 6, 0, tzinfo=timezone.utc
        ),
        audit_ended_at=datetime(
            2026, 12, 10, 12, 0, tzinfo=timezone.utc
        ),
        overall_status="INDETERMINATE",
        total_rules_evaluated=5,
        total_violations=1,
        coverage_status="NOT_ASSESSED",
        coverage_verified=False,
        history_complete=False,
        created_at=datetime(
            2026, 12, 10, 8, 3, tzinfo=timezone.utc
        ),
    )


def make_db():
    db = MagicMock()
    db.get.return_value = make_driver()
    db.scalar.return_value = 1
    db.scalars.return_value.all.return_value = [make_audit()]
    return db


def test_audit_history_returns_paginated_records():
    db = make_db()

    result = get_driver_audit_history(
        driver_id=1,
        page=1,
        page_size=10,
        start_date=None,
        end_date=None,
        overall_status=None,
        coverage_status=None,
        min_violations=None,
        max_violations=None,
        sort_by="audit_ended_at",
        sort_order="desc",
        db=db,
    )

    assert result.driver_id == 1
    assert result.driver_code == "DRV-001"
    assert result.total_audits == 1
    assert result.page == 1
    assert result.page_size == 10
    assert len(result.audits) == 1
    assert result.audits[0].audit_id == 35


def test_audit_history_includes_coverage_fields():
    db = make_db()

    result = get_driver_audit_history(
        driver_id=1,
        page=1,
        page_size=10,
        start_date=None,
        end_date=None,
        overall_status=None,
        coverage_status=None,
        min_violations=None,
        max_violations=None,
        sort_by="audit_ended_at",
        sort_order="desc",
        db=db,
    )

    audit = result.audits[0]

    assert audit.coverage_status == "NOT_ASSESSED"
    assert audit.coverage_verified is False
    assert audit.history_complete is False


def test_audit_history_returns_empty_page():
    db = make_db()
    db.scalar.return_value = 0
    db.scalars.return_value.all.return_value = []

    result = get_driver_audit_history(
        driver_id=1,
        page=2,
        page_size=10,
        start_date=None,
        end_date=None,
        overall_status=None,
        coverage_status=None,
        min_violations=None,
        max_violations=None,
        sort_by="audit_ended_at",
        sort_order="desc",
        db=db,
    )

    assert result.total_audits == 0
    assert result.audits == []


def test_audit_history_rejects_naive_start_date():
    db = make_db()

    with pytest.raises(HTTPException) as exc:
        get_driver_audit_history(
            driver_id=1,
            page=1,
            page_size=10,
            start_date=datetime(2026, 12, 1),
            end_date=None,
            overall_status=None,
            coverage_status=None,
            min_violations=None,
            max_violations=None,
            db=db,
        )

    assert exc.value.status_code == 422
    assert "timezone" in exc.value.detail


def test_audit_history_rejects_invalid_date_range():
    db = make_db()

    with pytest.raises(HTTPException) as exc:
        get_driver_audit_history(
            driver_id=1,
            page=1,
            page_size=10,
            start_date=datetime(
                2026, 12, 10, tzinfo=timezone.utc
            ),
            end_date=datetime(
                2026, 12, 9, tzinfo=timezone.utc
            ),
            overall_status=None,
            coverage_status=None,
            min_violations=None,
            max_violations=None,
            db=db,
        )

    assert exc.value.status_code == 422
    assert "start_date" in exc.value.detail


def test_audit_history_rejects_invalid_violation_range():
    db = make_db()

    with pytest.raises(HTTPException) as exc:
        get_driver_audit_history(
            driver_id=1,
            page=1,
            page_size=10,
            start_date=None,
            end_date=None,
            overall_status=None,
            coverage_status=None,
            min_violations=5,
            max_violations=2,
            db=db,
        )

    assert exc.value.status_code == 422
    assert "min_violations" in exc.value.detail


def test_audit_history_returns_404_for_unknown_driver():
    db = make_db()
    db.get.return_value = None

    with pytest.raises(HTTPException) as exc:
        get_driver_audit_history(
            driver_id=999,
            page=1,
            page_size=10,
            start_date=None,
            end_date=None,
            overall_status=None,
            coverage_status=None,
            min_violations=None,
            max_violations=None,
            db=db,
        )

    assert exc.value.status_code == 404


@pytest.mark.parametrize(
    ("sort_by", "sort_order", "expected_order"),
    [
        ("audit_ended_at", "asc", "audits.audit_ended_at ASC"),
        ("audit_ended_at", "desc", "audits.audit_ended_at DESC"),
        ("created_at", "asc", "audits.created_at ASC"),
        ("created_at", "desc", "audits.created_at DESC"),
        ("total_violations", "asc", "audits.total_violations ASC"),
        ("total_violations", "desc", "audits.total_violations DESC"),
    ],
)
def test_audit_history_sorting(
    sort_by,
    sort_order,
    expected_order,
):
    db = make_db()

    get_driver_audit_history(
        driver_id=1,
        page=1,
        page_size=10,
        start_date=None,
        end_date=None,
        overall_status=None,
        coverage_status=None,
        min_violations=None,
        max_violations=None,
        sort_by=sort_by,
        sort_order=sort_order,
        db=db,
    )

    statement = db.scalars.call_args[0][0]
    sql = str(statement)

    assert expected_order in sql
    assert "audits.id DESC" in sql
