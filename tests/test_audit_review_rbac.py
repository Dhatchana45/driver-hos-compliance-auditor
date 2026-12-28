
import pytest

from app.api.v1.audit_review import router


ALL_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
}

REVIEW_ROLES = {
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
    "path,method,expected_roles",
    [
        ("/hos/audit-reviews/{audit_id}/review", "POST", REVIEW_ROLES),
        ("/hos/audit-reviews/{audit_id}/review", "GET", ALL_ROLES),
        ("/hos/audit-reviews/{audit_id}/review", "PATCH", REVIEW_ROLES),
        (
            "/hos/audit-reviews/{audit_id}/review/status",
            "PATCH",
            REVIEW_ROLES,
        ),
    ],
)
def test_audit_review_endpoint_role_permissions(
    path,
    method,
    expected_roles,
):
    assert get_allowed_roles(path, method) == expected_roles
