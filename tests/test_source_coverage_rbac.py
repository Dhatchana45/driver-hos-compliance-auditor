
import pytest

from app.api.v1.source_coverage import router


ALL_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
}

WRITE_ROLES = {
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
    "path,method,expected_roles",
    [
        ("/hos/coverage/{driver_id}", "POST", WRITE_ROLES),
        ("/hos/coverage/{driver_id}", "GET", ALL_ROLES),
        (
            "/hos/coverage/{driver_id}/{coverage_id}",
            "GET",
            ALL_ROLES,
        ),
    ],
)
def test_source_coverage_endpoint_role_permissions(
    path,
    method,
    expected_roles,
):
    assert get_allowed_roles(path, method) == expected_roles
