from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.services.audit_execution_service import execute_driver_audit


UTC = timezone.utc
AS_OF = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)


def make_driver(active=True):
    return SimpleNamespace(
        id=1,
        driver_code="DRV-001",
        is_active=active,
        cycle_type="70_8",
    )


def test_rejects_naive_as_of():
    db = MagicMock()

    with pytest.raises(ValueError, match="timezone"):
        execute_driver_audit(
            db,
            driver_id=1,
            as_of=datetime(2026, 12, 17, 12, 0),
        )


def test_rejects_missing_driver():
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(ValueError, match="Driver not found"):
        execute_driver_audit(db, 1, AS_OF)


def test_rejects_inactive_driver():
    db = MagicMock()
    db.get.return_value = make_driver(active=False)

    with pytest.raises(ValueError, match="inactive driver"):
        execute_driver_audit(db, 1, AS_OF)


@patch("app.services.audit_execution_service.save_audit_result")
@patch("app.services.audit_execution_service.evaluate_driver_hos")
@patch("app.services.audit_execution_service.validate_timeline_data")
@patch("app.services.audit_execution_service.reconstruct_timeline")
@patch("app.services.audit_execution_service.assess_source_coverage")
def test_executes_and_persists_audit(
    mock_coverage,
    mock_reconstruct,
    mock_validate,
    mock_evaluate,
    mock_save,
):
    driver = make_driver()
    event = SimpleNamespace(
        event_time=datetime(2026, 12, 17, 10, 0, tzinfo=UTC),
        id=1,
    )
    db = MagicMock()
    db.get.return_value = driver
    db.scalars.return_value.all.side_effect = [
        [event],
        [],
    ]

    mock_coverage.return_value = {
        "coverage_status": "MISSING",
        "coverage_verified": False,
        "history_complete": False,
        "reason": "No source coverage available.",
    }
    mock_reconstruct.return_value = ["interval"]
    mock_validate.return_value = ["Timeline warning"]
    mock_evaluate.return_value = {
        "driver_id": 1,
        "driver_code": "DRV-001",
        "audit_started_at": None,
        "audit_ended_at": AS_OF,
        "overall_status": "INDETERMINATE",
        "total_rules_evaluated": 1,
        "total_violations": 0,
        "rules": [{"rule_code": "TEST", "status": "INDETERMINATE"}],
        "violations": [],
        "warnings": [],
    }
    mock_save.return_value = SimpleNamespace(id=99)

    result = execute_driver_audit(db, 1, AS_OF)

    assert result["audit_id"] == 99
    assert result["coverage_status"] == "MISSING"
    assert result["coverage_verified"] is False
    assert result["history_complete"] is False
    assert "Timeline warning" in result["warnings"]
    assert "No source coverage available." in result["warnings"]

    mock_evaluate.assert_called_once()
    mock_save.assert_called_once()


@patch("app.services.audit_execution_service.save_audit_result")
@patch("app.services.audit_execution_service.evaluate_driver_hos")
@patch("app.services.audit_execution_service.validate_timeline_data")
@patch("app.services.audit_execution_service.reconstruct_timeline")
@patch("app.services.audit_execution_service.assess_source_coverage")
def test_excludes_events_after_as_of(
    mock_coverage,
    mock_reconstruct,
    mock_validate,
    mock_evaluate,
    mock_save,
):
    driver = make_driver()

    eligible_event = SimpleNamespace(
        event_time=datetime(2026, 12, 17, 10, 0, tzinfo=UTC),
        id=1,
    )
    future_event = SimpleNamespace(
        event_time=datetime(2026, 12, 17, 13, 0, tzinfo=UTC),
        id=2,
    )

    db = MagicMock()
    db.get.return_value = driver
    db.scalars.return_value.all.side_effect = [
        [eligible_event, future_event],
        [],
    ]

    mock_coverage.return_value = {
        "coverage_status": "MISSING",
        "coverage_verified": False,
        "history_complete": False,
        "reason": "No coverage.",
    }
    mock_reconstruct.return_value = []
    mock_validate.return_value = []
    mock_evaluate.return_value = {
        "driver_id": 1,
        "driver_code": "DRV-001",
        "audit_started_at": None,
        "audit_ended_at": AS_OF,
        "overall_status": "INDETERMINATE",
        "total_rules_evaluated": 1,
        "total_violations": 0,
        "rules": [{"rule_code": "TEST", "status": "INDETERMINATE"}],
        "violations": [],
        "warnings": [],
    }
    mock_save.return_value = SimpleNamespace(id=100)

    execute_driver_audit(db, 1, AS_OF)

    assessed_events = mock_coverage.call_args.kwargs["events"]

    assert assessed_events == [eligible_event]
    assert future_event not in assessed_events
