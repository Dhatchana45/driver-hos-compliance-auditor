
from app.api.v1.audit_summary import router

ALL_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
}


def test_audit_summary_requires_all_authenticated_roles():
    route = next(
        route
        for route in router.routes
        if route.path == "/hos/audits/{driver_id}/{audit_id}/summary"
        and "GET" in route.methods
    )

    allowed_roles = None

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
                allowed_roles = set(value)
                break

        if allowed_roles is not None:
            break

    assert allowed_roles == ALL_ROLES
