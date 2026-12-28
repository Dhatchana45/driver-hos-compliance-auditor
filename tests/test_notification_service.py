from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.models.notification import Notification
from app.schemas.notification import NotificationCreate
from app.services.notification_service import (
    create_notification,
    get_notification,
    list_notifications,
    mark_all_notifications_as_read,
    mark_notification_as_read,
)


def make_notification(notification_id=1, is_read=False):
    return SimpleNamespace(
        id=notification_id,
        notification_type="SCHEDULED_AUDIT_SUCCEEDED",
        severity="INFO",
        title="Audit completed",
        message="Scheduled audit completed successfully.",
        driver_id=1,
        audit_id=68,
        schedule_id=1,
        is_read=is_read,
        read_at=None,
        created_at=datetime.now(timezone.utc),
    )


def make_db(total_records=1, notifications=None):
    db = MagicMock()
    db.scalar.return_value = total_records
    db.scalars.return_value.all.return_value = (
        notifications if notifications is not None else [make_notification()]
    )
    return db


def test_create_notification():
    db = make_db()

    notification_data = NotificationCreate(
        notification_type="SCHEDULED_AUDIT_SUCCEEDED",
        severity="INFO",
        title="Audit completed",
        message="Scheduled audit completed successfully.",
        driver_id=1,
        audit_id=68,
        schedule_id=1,
    )

    result = create_notification(db, notification_data)

    assert isinstance(result, Notification)
    assert result.title == "Audit completed"
    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_get_notification_returns_record():
    db = make_db()
    notification = make_notification()
    db.scalar.return_value = notification

    result = get_notification(db, 1)

    assert result.id == 1
    db.scalar.assert_called_once()


def test_get_notification_returns_none_when_missing():
    db = make_db()
    db.scalar.return_value = None

    result = get_notification(db, 999)

    assert result is None


def test_list_notifications_returns_paginated_records():
    db = make_db()

    result = list_notifications(db)

    assert result["total_records"] == 1
    assert result["page"] == 1
    assert result["page_size"] == 20
    assert result["total_pages"] == 1
    assert result["returned_count"] == 1
    assert result["has_next"] is False
    assert result["has_previous"] is False
    assert result["data"][0].id == 1


def test_list_notifications_with_filters():
    db = make_db()

    result = list_notifications(
        db,
        page=2,
        page_size=5,
        notification_type="SCHEDULED_AUDIT_SUCCEEDED",
        severity="INFO",
        is_read=False,
        driver_id=1,
    )

    assert result["page"] == 2
    assert result["page_size"] == 5
    db.scalar.assert_called_once()


def test_mark_notification_as_read():
    db = make_db()
    notification = make_notification(is_read=False)
    db.scalar.return_value = notification

    result = mark_notification_as_read(db, 1)

    assert result.is_read is True
    assert result.read_at is not None
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(notification)


def test_mark_already_read_notification_does_not_commit():
    db = make_db()
    notification = make_notification(is_read=True)
    db.scalar.return_value = notification

    result = mark_notification_as_read(db, 1)

    assert result.is_read is True
    db.commit.assert_not_called()


def test_mark_notification_as_read_returns_none_when_missing():
    db = make_db()
    db.scalar.return_value = None

    result = mark_notification_as_read(db, 999)

    assert result is None
    db.commit.assert_not_called()


def test_mark_all_notifications_as_read():
    db = make_db(notifications=[
        make_notification(1),
        make_notification(2),
    ])

    result = mark_all_notifications_as_read(db)

    assert result == 2
    db.commit.assert_called_once()
    assert all(
        notification.is_read for notification in db.scalars.return_value.all.return_value
    )


def test_mark_all_returns_zero_when_no_unread_notifications():
    db = make_db(notifications=[])

    result = mark_all_notifications_as_read(db)

    assert result == 0
    db.commit.assert_not_called()
