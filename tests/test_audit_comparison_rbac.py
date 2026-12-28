
from app.api.v1.audit_comparison import router

ALL_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
}


def get_allowed_roles(path: str) -> set[str]:
    route = next(
        route
        for route in router.routes
        if route.path == path and "GET" in route.methods
    )

    for dependency in route.dependant.dependencies:
        checker = dependency.call

        if checker is None:
            continue

        for cell in checker.__closure__ or ():
            value = cell.cell_contents

            if (
                isinstance(value, tuple)
                and all(isinstance(role, str) for role in value)
            ):
                return set(value)

    raise AssertionError(f"RBAC dependency not found for {path}")


def test_all_audit_comparison_endpoints_require_all_roles():
    paths = [
        "/hos/drivers/{driver_id}/audits/compare",
        "/hos/drivers/{driver_id}/audits/compare/export/pdf",
        "/hos/drivers/{driver_id}/audits/compare/export/csv",
        "/hos/drivers/{driver_id}/audits/compare/export/excel",
    ]

    for path in paths:
        assert get_allowed_roles(path) == ALL_ROLES
