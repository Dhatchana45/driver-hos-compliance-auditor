
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.services.audit_due_notification_service import (
    create_due_soon_notifications,
)


UTC = timezone.utc
NOW = datetime(2026, 12, 21, 8, 0, tzinfo=UTC)


def make_schedule(
    schedule_id=1,
    hours_until_due=12,
    is_active=True,
):
    return SimpleNamespace(
        id=schedule_id,
        driver_id=10,
        schedule_name="Weekly HOS Compliance Audit",
        next_due_at=NOW + timedelta(hours=hours_until_due),
        end_at=None,
        is_active=is_active,
    )


def make_db(schedules=None, existing_notification=None):
    db = MagicMock()
    db.scalars.return_value.all.return_value = schedules or []
    db.scalar.return_value = existing_notification
    return db


@patch(
    "app.services.audit_due_notification_service.create_notification"
)
def test_creates_due_soon_notification(mock_create):
    schedule = make_schedule()
    db = make_db([schedule])

    result = create_due_soon_notifications(db, now=NOW)

    assert result == 1
    mock_create.assert_called_once()

    notification_data = mock_create.call_args.kwargs["notification_data"]

    assert notification_data.notification_type == "AUDIT_DUE_SOON"
    assert notification_data.severity == "WARNING"
    assert notification_data.driver_id == 10
    assert notification_data.schedule_id == 1
    assert "Weekly HOS Compliance Audit" in notification_data.message


@patch(
    "app.services.audit_due_notification_service.create_notification"
)
def test_does_not_duplicate_existing_notification(mock_create):
    schedule = make_schedule()
    db = make_db([schedule], existing_notification=5)

    result = create_due_soon_notifications(db, now=NOW)

    assert result == 0
    mock_create.assert_not_called()


@patch(
    "app.services.audit_due_notification_service.create_notification"
)
def test_returns_zero_when_no_schedules_are_due(mock_create):
    db = make_db([])

    result = create_due_soon_notifications(db, now=NOW)

    assert result == 0
    mock_create.assert_not_called()


@patch(
    "app.services.audit_due_notification_service.create_notification"
)
def test_handles_notification_creation_failure(mock_create):
    schedule = make_schedule()
    db = make_db([schedule])
    mock_create.side_effect = RuntimeError("Database unavailable")

    result = create_due_soon_notifications(db, now=NOW)

    assert result == 0
    db.rollback.assert_called_once()


def test_rejects_naive_datetime():
    db = make_db()

    with pytest.raises(ValueError, match="timezone"):
        create_due_soon_notifications(
            db,
            now=datetime(2026, 12, 21, 8, 0),
        )
