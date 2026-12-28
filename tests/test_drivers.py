
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.api.v1.drivers import (
    create_driver,
    get_driver,
    list_drivers,
    update_driver,
    update_driver_status,
)
from app.models.driver import Driver
from app.schemas.driver import DriverCreate, DriverUpdate


def make_driver(
    driver_id=1,
    driver_code="DRV-001",
    full_name="John Smith Updated",
    carrier_name="ABC Transport",
    cycle_type="70_8",
    is_active=True,
):
    return SimpleNamespace(
        id=driver_id,
        driver_code=driver_code,
        full_name=full_name,
        carrier_name=carrier_name,
        cycle_type=cycle_type,
        timezone="America/Chicago",
        is_active=is_active,
    )


def make_db(total_records=1, drivers=None):
    db = MagicMock()
    db.scalar.return_value = total_records
    db.scalars.return_value.all.return_value = (
        drivers if drivers is not None else [make_driver()]
    )
    return db


def call_list_drivers(db, **overrides):
    params = {
        "search": None,
        "carrier_name": None,
        "cycle_type": None,
        "is_active": None,
        "page": 1,
        "page_size": 20,
        "db": db,
    }
    params.update(overrides)
    return list_drivers(**params)


def test_list_drivers_returns_paginated_records():
    db = make_db()

    result = call_list_drivers(db)

    assert result["total_records"] == 1
    assert result["page"] == 1
    assert result["page_size"] == 20
    assert result["total_pages"] == 1
    assert result["returned_count"] == 1
    assert result["has_next"] is False
    assert result["has_previous"] is False
    assert result["data"][0].driver_code == "DRV-001"


def test_list_drivers_search_by_driver_code():
    db = make_db()

    result = call_list_drivers(db, search="DRV-001")

    assert result["total_records"] == 1
    assert result["returned_count"] == 1
    db.scalar.assert_called_once()


def test_list_drivers_search_by_name():
    db = make_db()

    result = call_list_drivers(db, search="John Smith")

    assert result["total_records"] == 1
    assert result["returned_count"] == 1


def test_list_drivers_filter_by_carrier():
    db = make_db()

    result = call_list_drivers(
        db,
        carrier_name="ABC Transport",
    )

    assert result["total_records"] == 1
    assert result["data"][0].carrier_name == "ABC Transport"


def test_list_drivers_filter_by_cycle_type():
    db = make_db()

    result = call_list_drivers(db, cycle_type="70_8")

    assert result["total_records"] == 1


def test_list_drivers_filter_by_active_status():
    db = make_db()

    result = call_list_drivers(db, is_active=True)

    assert result["total_records"] == 1


def test_list_drivers_filter_by_inactive_status():
    db = make_db(total_records=0, drivers=[])

    result = call_list_drivers(db, is_active=False)

    assert result["total_records"] == 0
    assert result["returned_count"] == 0
    assert result["data"] == []


def test_list_drivers_rejects_invalid_cycle_type():
    db = make_db()

    with pytest.raises(HTTPException) as exc_info:
        call_list_drivers(db, cycle_type="50_5")

    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == (
        "cycle_type must be either 60_7 or 70_8."
    )


def test_list_drivers_pagination_beyond_last_page():
    db = make_db(total_records=1, drivers=[])

    result = call_list_drivers(
        db,
        page=2,
        page_size=1,
    )

    assert result["total_records"] == 1
    assert result["total_pages"] == 1
    assert result["returned_count"] == 0
    assert result["has_next"] is False
    assert result["has_previous"] is True
    assert result["data"] == []


def make_driver_create_payload(**overrides):
    data = {
        "driver_code": "DRV-002",
        "full_name": "Michael Johnson",
        "carrier_name": "ABC Transport",
        "cycle_type": "70_8",
        "timezone": "America/Chicago",
    }
    data.update(overrides)
    return DriverCreate(**data)


def test_create_driver_success():
    db = MagicMock()
    db.scalar.return_value = None

    payload = make_driver_create_payload()

    result = create_driver(
        payload=payload,
        db=db,
    )

    assert isinstance(result, Driver)
    assert result.driver_code == "DRV-002"
    assert result.full_name == "Michael Johnson"
    assert result.carrier_name == "ABC Transport"
    assert result.cycle_type == "70_8"
    assert result.timezone == "America/Chicago"

    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_create_driver_rejects_duplicate_code():
    db = MagicMock()
    db.scalar.return_value = make_driver()

    with pytest.raises(HTTPException) as exc_info:
        create_driver(
            payload=make_driver_create_payload(),
            db=db,
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "Driver code already exists."
    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_create_driver_rejects_invalid_timezone():
    db = MagicMock()

    with pytest.raises(HTTPException) as exc_info:
        create_driver(
            payload=make_driver_create_payload(
                timezone="Invalid/Timezone"
            ),
            db=db,
        )

    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == "Invalid IANA timezone."
    db.scalar.assert_not_called()


def test_get_driver_success():
    db = MagicMock()
    driver = make_driver()
    db.get.return_value = driver

    result = get_driver(driver_id=1, db=db)

    assert result == driver
    db.get.assert_called_once()


def test_get_driver_not_found():
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        get_driver(driver_id=999, db=db)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Driver not found."


def test_update_driver_success():
    db = MagicMock()
    driver = make_driver()
    db.get.return_value = driver
    db.scalar.return_value = None

    payload = DriverUpdate(full_name="Michael Johnson")

    result = update_driver(
        driver_id=1,
        payload=payload,
        db=db,
    )

    assert result.full_name == "Michael Johnson"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(driver)


def test_update_driver_rejects_empty_update():
    db = MagicMock()
    db.get.return_value = make_driver()

    with pytest.raises(HTTPException) as exc_info:
        update_driver(
            driver_id=1,
            payload=DriverUpdate(),
            db=db,
        )

    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == (
        "At least one field must be provided."
    )
    db.commit.assert_not_called()


def test_update_driver_rejects_missing_driver():
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        update_driver(
            driver_id=999,
            payload=DriverUpdate(full_name="Updated Name"),
            db=db,
        )

    assert exc_info.value.status_code == 404


def test_update_driver_rejects_duplicate_code():
    db = MagicMock()
    db.get.return_value = make_driver()
    db.scalar.return_value = make_driver(
        driver_id=2,
        driver_code="DRV-002",
    )

    with pytest.raises(HTTPException) as exc_info:
        update_driver(
            driver_id=1,
            payload=DriverUpdate(driver_code="DRV-002"),
            db=db,
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "Driver code already exists."


def test_update_driver_rejects_invalid_timezone():
    db = MagicMock()
    db.get.return_value = make_driver()

    with pytest.raises(HTTPException) as exc_info:
        update_driver(
            driver_id=1,
            payload=DriverUpdate(timezone="Invalid/Timezone"),
            db=db,
        )

    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == "Invalid IANA timezone."


def test_update_driver_status_success():
    db = MagicMock()
    driver = make_driver()
    db.get.return_value = driver

    result = update_driver_status(
        driver_id=1,
        is_active=False,
        db=db,
    )

    assert result.is_active is False
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(driver)


def test_update_driver_status_not_found():
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        update_driver_status(
            driver_id=999,
            is_active=False,
            db=db,
        )

    assert exc_info.value.status_code == 404
    db.commit.assert_not_called()
