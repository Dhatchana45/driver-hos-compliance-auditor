
import pytest

from app.api.v1.carriers import router


ALL_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
}

MANAGER_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
}


def get_route(path: str, method: str):
    for route in router.routes:
        if route.path == path and method in route.methods:
            return route
    raise AssertionError(f"Route not found: {method} {path}")


def get_allowed_roles(path: str, method: str):
    route = get_route(path, method)

    role_dependencies = [
        dependency.call
        for dependency in route.dependant.dependencies
        if dependency.call is not None
    ]

    for dependency in role_dependencies:
        closure = dependency.__closure__ or ()

        for cell in closure:
            value = cell.cell_contents

            if isinstance(value, tuple) and all(
                isinstance(role, str) for role in value
            ):
                return set(value)

    raise AssertionError(
        f"Role dependency not found: {method} {path}"
    )


@pytest.mark.parametrize(
    "path,method,expected_roles",
    [
        ("/carriers/", "POST", MANAGER_ROLES),
        ("/carriers/", "GET", ALL_ROLES),
        ("/carriers/{carrier_id}", "GET", ALL_ROLES),
        ("/carriers/{carrier_id}", "PATCH", MANAGER_ROLES),
        ("/carriers/{carrier_id}/status", "PATCH", MANAGER_ROLES),
        ("/carriers/{carrier_id}/drivers", "GET", ALL_ROLES),
    ],
)
def test_carrier_endpoint_role_permissions(
    path,
    method,
    expected_roles,
):
    assert get_allowed_roles(path, method) == expected_roles
