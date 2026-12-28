
from datetime import datetime

from django.contrib import messages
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

INGEST_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
)


@role_required(*READ_ROLES)
def hos_logs_list_view(request):
    token = request.session.get("access_token")
    user = request.current_api_user
    user_role = user.get("role")

    events = None
    error = None
    driver_id = request.GET.get("driver_id", "").strip()

    # Drivers can view only their own HOS logs.
    if user_role == "DRIVER":
        linked_driver_id = user.get("driver_id")

        if not linked_driver_id:
            error = "No approved driver profile is linked to your account."
        else:
            driver_id = str(linked_driver_id)

    # Retrieve HOS events when a valid driver ID is available.
    if driver_id and not error:
        if not driver_id.isdigit() or int(driver_id) < 1:
            error = "Please enter a valid driver ID."
        else:
            response = api_request(
                "GET",
                f"/hos/events/{driver_id}",
                token=token,
            )

            if response is None:
                error = "Unable to connect to the HOS Logs service."

            elif response.status_code == 200:
                events = response.json()

            elif response.status_code == 401:
                request.session.flush()
                return redirect("login")

            elif response.status_code == 403:
                error = "You do not have permission to view these HOS logs."

            elif response.status_code == 404:
                error = "Driver not found."

            else:
                error = (
                    f"Unable to retrieve HOS logs. "
                    f"API status: {response.status_code}. "
                    f"Details: {response.text}"
                )

    return render(
        request,
        "hos_logs/hos_logs_list.html",
        {
            "events": events,
            "error": error,
            "driver_id": driver_id,
            "user_role": user_role,
            "can_ingest": user_role in INGEST_ROLES,
        },
    )


@role_required(*INGEST_ROLES)
def hos_logs_ingest_view(request):
    token = request.session.get("access_token")

    if request.method == "GET":
        return render(
            request,
            "hos_logs/hos_logs_ingest.html",
        )

    driver_id = request.POST.get("driver_id", "").strip()
    event_ids = request.POST.getlist("event_id")
    event_times = request.POST.getlist("event_time")
    statuses = request.POST.getlist("status")
    sources = request.POST.getlist("source")

    if not driver_id.isdigit() or int(driver_id) < 1:
        messages.error(request, "Please enter a valid driver ID.")
        return redirect("hos_logs_ingest")

    if not event_ids or not (
        len(event_ids) == len(event_times) == len(statuses) == len(sources)
    ):
        messages.error(request, "Invalid event batch.")
        return redirect("hos_logs_ingest")

    events = []

    for event_id, event_time, status, source in zip(
        event_ids, event_times, statuses, sources
    ):
        event_id = event_id.strip()
        status = status.strip()
        source = source.strip() or "API"

        if not event_id or status not in [
            "OFF_DUTY",
            "SLEEPER_BERTH",
            "DRIVING",
            "ON_DUTY_NOT_DRIVING",
        ]:
            messages.error(request, "Invalid event ID or duty status.")
            return redirect("hos_logs_ingest")

        try:
            parsed_time = datetime.fromisoformat(event_time)

            if parsed_time.tzinfo is None or parsed_time.utcoffset() is None:
                raise ValueError

        except (ValueError, TypeError):
            messages.error(
                request,
                f"Invalid timezone-aware event time for event {event_id}.",
            )
            return redirect("hos_logs_ingest")

        events.append({
            "event_id": event_id,
            "event_time": parsed_time.isoformat(),
            "status": status,
            "source": source,
        })

    response = api_request(
        "POST",
        "/hos/events/ingest",
        token=token,
        data={
            "driver_id": int(driver_id),
            "events": events,
        },
    )

    if response is None:
        messages.error(
            request,
            "Unable to connect to the HOS Logs service.",
        )

    elif response.status_code == 401:
        request.session.flush()
        return redirect("login")

    elif response.status_code == 201:
        result = response.json()

        messages.success(
            request,
            f"Batch received: {result.get('received', 0)}, "
            f"inserted: {result.get('inserted', 0)}, "
            f"duplicates: {result.get('duplicates', 0)}.",
        )

    else:
        try:
            detail = response.json().get(
                "detail",
                "Unable to ingest HOS events.",
            )
        except ValueError:
            detail = "Unable to ingest HOS events."

        messages.error(request, detail)

    return redirect(f"/hos-logs/?driver_id={driver_id}")
