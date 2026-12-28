
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.services.audit_schedule_runner_service import (
    run_due_audit_schedules,
)


UTC = timezone.utc
NOW = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
DUE = datetime(2026, 12, 21, 9, 0, tzinfo=UTC)


def make_schedule():
    return SimpleNamespace(
        id=1,
        driver_id=10,
        frequency="WEEKLY",
        next_due_at=DUE,
        end_at=None,
        is_active=True,
        last_run_at=None,
        last_completed_at=None,
    )


def make_execution():
    return SimpleNamespace(
        id=101,
        audit_id=None,
        status="RUNNING",
        completed_at=None,
        error_message=None,
    )



def configure_db(schedule, execution):
    db = MagicMock()

    # First query returns the due schedule.
    # Second query returns None because that schedule was processed.
    db.scalars.return_value.first.side_effect = [
        schedule,
        None,
    ]

    def get_record(model, record_id):
        if record_id == 101:
            return execution
        if record_id == 1:
            return schedule
        return None

    db.get.side_effect = get_record
    return db

@patch(
    "app.services.audit_schedule_runner_service.AuditScheduleExecution"
)
@patch(
    "app.services.audit_schedule_runner_service.execute_driver_audit"
)
def test_successful_scheduled_audit(
    mock_execute,
    mock_execution_model,
):
    schedule = make_schedule()
    execution = make_execution()
    db = configure_db(schedule, execution)

    mock_execution_model.return_value = execution
    mock_execute.return_value = {"audit_id": 501}

    result = run_due_audit_schedules(db, now=NOW)

    assert result == [
        {
            "schedule_id": 1,
            "execution_id": 101,
            "audit_id": 501,
            "status": "SUCCEEDED",
        }
    ]

    assert execution.status == "SUCCEEDED"
    assert execution.audit_id == 501
    assert execution.completed_at is not None
    assert schedule.last_completed_at is not None
    assert schedule.next_due_at > DUE

    mock_execute.assert_called_once_with(
        db=db,
        driver_id=10,
        as_of=DUE,
    )


@patch(
    "app.services.audit_schedule_runner_service.AuditScheduleExecution"
)
@patch(
    "app.services.audit_schedule_runner_service.execute_driver_audit"
)
def test_failed_scheduled_audit(
    mock_execute,
    mock_execution_model,
):
    schedule = make_schedule()
    execution = make_execution()
    db = configure_db(schedule, execution)

    mock_execution_model.return_value = execution
    mock_execute.side_effect = ValueError("Driver not found.")

    result = run_due_audit_schedules(db, now=NOW)

    assert result[0]["status"] == "FAILED"
    assert result[0]["schedule_id"] == 1
    assert result[0]["execution_id"] == 101
    assert result[0]["error_message"] == "Driver not found."

    assert execution.status == "FAILED"
    assert execution.error_message == "Driver not found."
    assert execution.completed_at is not None


def test_rejects_naive_now():
    db = MagicMock()

    with pytest.raises(ValueError, match="timezone"):
        run_due_audit_schedules(
            db,
            now=datetime(2026, 12, 21, 10, 0),
        )


def test_rejects_invalid_batch_size():
    db = MagicMock()

    with pytest.raises(ValueError, match="batch_size"):
        run_due_audit_schedules(
            db,
            now=NOW,
            batch_size=0,
        )



def test_returns_empty_when_no_schedules_are_due():
    db = MagicMock()
    db.scalars.return_value.first.return_value = None

    result = run_due_audit_schedules(db, now=NOW)

    assert result == []
    db.add.assert_not_called()
