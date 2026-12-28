
import pytest

from app.api.v1.audits import router


ALLOWED_ROLES = {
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


def test_hos_audit_endpoint_role_permissions():
    allowed_roles = get_allowed_roles(
        "/hos/audit/{driver_id}",
        "POST",
    )

    assert allowed_roles == ALLOWED_ROLES
    assert "VIEWER" not in allowed_roles
