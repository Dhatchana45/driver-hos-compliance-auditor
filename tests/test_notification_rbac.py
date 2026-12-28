
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import app.api.v1.notifications as notifications
from app.api.v1.notifications import router
from app.api.dependencies import get_current_user


ALL_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
}

READ_STATUS_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
}


def get_route(path: str, method: str):
    for route in router.routes:
        if route.path == path and method in route.methods:
            return route

    raise AssertionError(f"Route not found: {method} {path}")


def get_allowed_roles(path: str, method: str):
    route = get_route(path, method)

    for dependency in route.dependant.dependencies:
        checker = dependency.call

        if checker is None:
            continue

        for cell in checker.__closure__ or ():
            value = cell.cell_contents

            if isinstance(value, tuple) and all(
                isinstance(role, str) for role in value
            ):
                return set(value)

    raise AssertionError(
        f"Role dependency not found: {method} {path}"
    )


@pytest.mark.parametrize(
    "path,method",
    [
        ("/notifications/", "GET"),
        ("/notifications/{notification_id}", "GET"),
    ],
)
def test_notification_get_endpoints_use_manual_role_validation(
    path,
    method,
):
    route = get_route(path, method)

    assert set(notifications.STAFF_READ_ROLES) == ALL_ROLES

    dependency_functions = {
        dependency.call
        for dependency in route.dependant.dependencies
    }

    assert get_current_user in dependency_functions


@pytest.mark.parametrize(
    "path,method,expected_roles",
    [
        (
            "/notifications/{notification_id}/read",
            "PATCH",
            READ_STATUS_ROLES,
        ),
        (
            "/notifications/read-all",
            "PATCH",
            READ_STATUS_ROLES,
        ),
    ],
)
def test_notification_update_role_permissions(
    path,
    method,
    expected_roles,
):
    assert get_allowed_roles(path, method) == expected_roles


def test_driver_can_only_list_own_notifications(monkeypatch):
    driver_user = SimpleNamespace(role="DRIVER")
    linked_driver = SimpleNamespace(id=10)

    captured = {}

    monkeypatch.setattr(
        notifications,
        "get_linked_driver",
        lambda user, db: linked_driver,
    )

    def mock_list_notifications(**kwargs):
        captured.update(kwargs)
        return {"items": []}

    monkeypatch.setattr(
        notifications,
        "list_notifications",
        mock_list_notifications,
    )

    notifications.get_notifications(
        page=1,
        page_size=20,
        notification_type=None,
        severity=None,
        is_read=None,
        driver_id=None,
        current_user=driver_user,
        db=object(),
    )

    assert captured["driver_id"] == linked_driver.id


def test_driver_cannot_list_another_drivers_notifications(monkeypatch):
    driver_user = SimpleNamespace(role="DRIVER")
    linked_driver = SimpleNamespace(id=10)

    monkeypatch.setattr(
        notifications,
        "get_linked_driver",
        lambda user, db: linked_driver,
    )

    with pytest.raises(HTTPException) as exc_info:
        notifications.get_notifications(
            page=1,
            page_size=20,
            notification_type=None,
            severity=None,
            is_read=None,
            driver_id=20,
            current_user=driver_user,
            db=object(),
        )

    assert exc_info.value.status_code == 403


def test_driver_can_view_own_notification(monkeypatch):
    driver_user = SimpleNamespace(role="DRIVER")
    linked_driver = SimpleNamespace(id=10)
    notification = SimpleNamespace(driver_id=10)

    monkeypatch.setattr(
        notifications,
        "get_linked_driver",
        lambda user, db: linked_driver,
    )

    monkeypatch.setattr(
        notifications,
        "get_notification",
        lambda db, notification_id: notification,
    )

    result = notifications.get_notification_details(
        notification_id=1,
        current_user=driver_user,
        db=object(),
    )

    assert result == notification


def test_driver_cannot_view_another_drivers_notification(monkeypatch):
    driver_user = SimpleNamespace(role="DRIVER")
    linked_driver = SimpleNamespace(id=10)
    notification = SimpleNamespace(driver_id=20)

    monkeypatch.setattr(
        notifications,
        "get_linked_driver",
        lambda user, db: linked_driver,
    )

    monkeypatch.setattr(
        notifications,
        "get_notification",
        lambda db, notification_id: notification,
    )

    with pytest.raises(HTTPException) as exc_info:
        notifications.get_notification_details(
            notification_id=1,
            current_user=driver_user,
            db=object(),
        )

    assert exc_info.value.status_code == 403


@pytest.mark.parametrize(
    "role",
    ["UNKNOWN", "GUEST"],
)
def test_unauthorized_role_cannot_list_notifications(role):
    user = SimpleNamespace(role=role)

    with pytest.raises(HTTPException) as exc_info:
        notifications.get_notifications(
            page=1,
            page_size=20,
            notification_type=None,
            severity=None,
            is_read=None,
            driver_id=None,
            current_user=user,
            db=object(),
        )

    assert exc_info.value.status_code == 403
