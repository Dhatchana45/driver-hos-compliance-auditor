
import pytest
from pydantic import ValidationError

from app.schemas.driver import DriverCreate, DriverUpdate


def valid_driver_data():
    return {
        "driver_code": "DRV-002",
        "full_name": "Michael Johnson",
        "carrier_name": "ABC Transport",
        "cycle_type": "70_8",
        "timezone": "America/Chicago",
    }


def test_driver_create_accepts_valid_data():
    driver = DriverCreate(**valid_driver_data())

    assert driver.driver_code == "DRV-002"
    assert driver.full_name == "Michael Johnson"
    assert driver.cycle_type == "70_8"


def test_driver_create_uses_default_values():
    data = valid_driver_data()
    data.pop("cycle_type")
    data.pop("timezone")

    driver = DriverCreate(**data)

    assert driver.cycle_type == "70_8"
    assert driver.timezone == "America/Chicago"


def test_driver_create_rejects_invalid_cycle_type():
    data = valid_driver_data()
    data["cycle_type"] = "50_5"

    with pytest.raises(ValidationError):
        DriverCreate(**data)


def test_driver_create_rejects_missing_driver_code():
    data = valid_driver_data()
    data.pop("driver_code")

    with pytest.raises(ValidationError):
        DriverCreate(**data)


def test_driver_create_rejects_short_driver_code():
    data = valid_driver_data()
    data["driver_code"] = "A"

    with pytest.raises(ValidationError):
        DriverCreate(**data)


def test_driver_update_accepts_partial_data():
    driver = DriverUpdate(full_name="Michael Johnson Updated")

    assert driver.full_name == "Michael Johnson Updated"
    assert driver.model_dump(exclude_unset=True) == {
        "full_name": "Michael Johnson Updated"
    }


def test_driver_update_accepts_valid_cycle_type():
    driver = DriverUpdate(cycle_type="60_7")

    assert driver.cycle_type == "60_7"


def test_driver_update_rejects_null_full_name():
    with pytest.raises(ValidationError):
        DriverUpdate(full_name=None)


def test_driver_update_rejects_null_timezone():
    with pytest.raises(ValidationError):
        DriverUpdate(timezone=None)


def test_driver_update_rejects_invalid_cycle_type():
    with pytest.raises(ValidationError):
        DriverUpdate(cycle_type="50_5")


def test_driver_update_rejects_empty_update():
    driver = DriverUpdate()

    assert driver.model_dump(exclude_unset=True) == {}
