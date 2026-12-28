
from app.api.v1.timelines import router


ALL_ROLES = {
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
}


def test_hos_timeline_all_authenticated_roles():
    path = "/hos/timeline/{driver_id}"

    route = next(
        (
            route
            for route in router.routes
            if route.path == path and "GET" in route.methods
        ),
        None,
    )

    assert route is not None

    for dependency in route.dependant.dependencies:
        checker = dependency.call

        if checker is None:
            continue

        for cell in checker.__closure__ or ():
            value = cell.cell_contents

            if isinstance(value, tuple) and all(
                isinstance(role, str) for role in value
            ):
                assert set(value) == ALL_ROLES
                return

    raise AssertionError("RBAC roles not found")
