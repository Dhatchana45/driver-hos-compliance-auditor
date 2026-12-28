
import pytest

from app.api.v1.audit_investigation_export import router


ALL_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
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

    raise AssertionError(f"RBAC roles not found for {path}")


@pytest.mark.parametrize(
    "path",
    [
        "/hos/drivers/{driver_id}/audits/{audit_id}/investigation/export/csv",
        "/hos/drivers/{driver_id}/audits/{audit_id}/investigation/export/pdf",
        "/hos/drivers/{driver_id}/audits/{audit_id}/investigation/export/excel",
    ],
)
def test_investigation_export_routes_allow_all_authenticated_roles(path):
    assert get_allowed_roles(path, "GET") == ALL_ROLES
