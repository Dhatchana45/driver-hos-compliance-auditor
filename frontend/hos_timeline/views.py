
from datetime import datetime, timezone

from django.shortcuts import redirect, render

from accounts.api_client import api_request
from accounts.permissions import role_required


READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
    "DRIVER",
)


@role_required(*READ_ROLES)
def hos_timeline_view(request):
    token = request.session.get("access_token")
    current_role = request.current_api_user.get("role")

    events = None
    error = None
    timeline_data = None
    warnings = []
    driver_id = request.GET.get("driver_id", "").strip()

    if driver_id:
        if not driver_id.isdigit() or int(driver_id) < 1:
            error = "Please enter a valid driver ID."
        else:
            as_of = datetime.now(timezone.utc).isoformat()

            response = api_request(
                "GET",
                f"/hos/timeline/{driver_id}",
                token=token,
                params={"as_of": as_of},
            )

            if response is None:
                error = "Unable to connect to the HOS timeline service."

            elif response.status_code == 200:
                data = response.json()
                timeline_data = data
                events = data.get("intervals", [])
                warnings = data.get("data_quality_warnings", [])

            elif response.status_code == 401:
                request.session.flush()
                return redirect("login")

            elif response.status_code == 403:
                error = "You do not have permission to access this driver's timeline."

            elif response.status_code == 404:
                error = "No timeline records found for this driver."

            else:
                error = (
                    f"Unable to retrieve the HOS timeline. "
                    f"API status: {response.status_code}. "
                    f"Details: {response.text}"
                )

    return render(
        request,
        "hos_timeline/hos_timeline.html",
        {
            "events": events,
            "error": error,
            "driver_id": driver_id,
            "timeline_data": timeline_data,
            "warnings": warnings,
            "is_driver": current_role == "DRIVER",
            "can_select_driver": current_role != "DRIVER",
        },
    )
