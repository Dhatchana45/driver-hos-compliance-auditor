
from datetime import datetime

from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.api_client import api_request
from accounts.permissions import role_required


READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)

WRITE_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
)


def handle_api_error(request, response, fallback):
    if response is None:
        messages.error(request, "Unable to connect to the API.")
        return False

    if response.status_code == 401:
        request.session.flush()
        return None

    if response.status_code == 403:
        messages.error(request, "You do not have permission to perform this action.")
        return False

    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", fallback)
        except (ValueError, AttributeError):
            detail = fallback

        messages.error(request, detail)
        return False

    return True


@role_required(*READ_ROLES)
def schedule_list_view(request):
    token = request.session.get("access_token")

    schedules = []
    error = None

    params = {
        "page": 1,
        "page_size": 20,
    }

    driver_id = request.GET.get("driver_id", "").strip()
    frequency = request.GET.get("frequency", "").strip()
    is_active = request.GET.get("is_active", "").strip()
    search = request.GET.get("search", "").strip()

    if driver_id:
        if not driver_id.isdigit() or int(driver_id) < 1:
            error = "Please enter a valid driver ID."
        else:
            params["driver_id"] = int(driver_id)

    if frequency:
        params["frequency"] = frequency

    if is_active in ("true", "false"):
        params["is_active"] = is_active == "true"

    if search:
        params["search"] = search

    if not error:
        response = api_request(
            "GET",
            "/audit-schedules/",
            token=token,
            params=params,
        )

        if response is None:
            error = "Unable to connect to the scheduling service."
        elif response.status_code == 200:
            schedules = response.json().get("data", [])
        elif response.status_code == 401:
            request.session.flush()
            return redirect("login")
        else:
            error = (
                f"Unable to retrieve schedules. "
                f"API status: {response.status_code}. "
                f"Details: {response.text}"
            )

    return render(
        request,
        "hos_schedule_ui/schedule_list.html",
        {
            "schedules": schedules,
            "error": error,
            "driver_id": driver_id,
            "frequency": frequency,
            "is_active": is_active,
            "search": search,
            "can_manage_schedules": (
                request.current_api_user.get("role") in WRITE_ROLES
            ),
        },
    )


@role_required(*WRITE_ROLES)
def schedule_create_view(request):
    token = request.session.get("access_token")
    error = None

    if request.method == "POST":
        try:
            driver_id = request.POST.get("driver_id", "").strip()
            schedule_name = request.POST.get("schedule_name", "").strip()
            frequency = request.POST.get("frequency", "").strip()
            start_value = request.POST.get("start_at", "").strip()
            end_value = request.POST.get("end_at", "").strip()
            notes = request.POST.get("notes", "").strip()

            if not driver_id.isdigit() or int(driver_id) < 1:
                raise ValueError("Please enter a valid driver ID.")

            if not schedule_name:
                raise ValueError("Schedule name is required.")

            if frequency not in ("DAILY", "WEEKLY", "MONTHLY"):
                raise ValueError("Please select a valid frequency.")

            if not start_value:
                raise ValueError("Start date and time are required.")

            start_at = datetime.fromisoformat(start_value)

            if timezone.is_naive(start_at):
                start_at = timezone.make_aware(start_at)

            end_at = None

            if end_value:
                end_at = datetime.fromisoformat(end_value)

                if timezone.is_naive(end_at):
                    end_at = timezone.make_aware(end_at)

            if end_at and end_at < start_at:
                raise ValueError(
                    "End date cannot be earlier than start date."
                )

            payload = {
                "driver_id": int(driver_id),
                "schedule_name": schedule_name,
                "frequency": frequency,
                "start_at": start_at.isoformat(),
                "end_at": end_at.isoformat() if end_at else None,
                "notes": notes or None,
            }

            response = api_request(
                "POST",
                "/audit-schedules/",
                token=token,
                data=payload,
            )

            if response is None:
                error = "Unable to connect to the scheduling service."
            elif response.status_code in (200, 201):
                messages.success(
                    request,
                    "Audit schedule created successfully.",
                )
                return redirect("schedule_list")
            elif response.status_code == 401:
                request.session.flush()
                return redirect("login")
            else:
                try:
                    error = response.json().get(
                        "detail",
                        "Unable to create schedule.",
                    )
                except (ValueError, AttributeError):
                    error = "Unable to create schedule."

        except ValueError as exc:
            error = str(exc)

    return render(
        request,
        "hos_schedule_ui/schedule_create.html",
        {"error": error},
    )


@role_required(*READ_ROLES)
def schedule_detail_view(request, schedule_id):
    token = request.session.get("access_token")

    response = api_request(
        "GET",
        f"/audit-schedules/{schedule_id}",
        token=token,
    )

    if response is None:
        return render(
            request,
            "hos_schedule_ui/schedule_detail.html",
            {"error": "Unable to connect to the scheduling service."},
        )

    if response.status_code == 401:
        request.session.flush()
        return redirect("login")

    if response.status_code != 200:
        return render(
            request,
            "hos_schedule_ui/schedule_detail.html",
            {
                "error": (
                    f"Unable to retrieve schedule. "
                    f"API status: {response.status_code}. "
                    f"Details: {response.text}"
                )
            },
        )

    return render(
        request,
        "hos_schedule_ui/schedule_detail.html",
        {
            "schedule": response.json(),
            "can_manage_schedules": (
                request.current_api_user.get("role") in WRITE_ROLES
            ),
        },
    )


@role_required(*WRITE_ROLES)
def schedule_update_view(request, schedule_id):
    token = request.session.get("access_token")

    detail_response = api_request(
        "GET",
        f"/audit-schedules/{schedule_id}",
        token=token,
    )

    if detail_response is None:
        messages.error(request, "Unable to connect to the API.")
        return redirect("schedule_list")

    if detail_response.status_code == 401:
        request.session.flush()
        return redirect("login")

    if detail_response.status_code != 200:
        messages.error(request, "Unable to load schedule details.")
        return redirect("schedule_list")

    schedule = detail_response.json()

    def format_datetime(value):
        if not value:
            return ""

        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
        return parsed.strftime("%Y-%m-%dT%H:%M")

    if request.method == "POST":
        schedule_name = request.POST.get("schedule_name", "").strip()
        frequency = request.POST.get("frequency", "").strip()
        start_at = request.POST.get("start_at", "").strip()
        end_at = request.POST.get("end_at", "").strip()
        notes = request.POST.get("notes", "").strip()

        errors = []

        if len(schedule_name) < 2:
            errors.append(
                "Schedule name must contain at least 2 characters."
            )

        if frequency not in ("DAILY", "WEEKLY", "MONTHLY"):
            errors.append("Select a valid frequency.")

        if not start_at:
            errors.append("Start date and time are required.")

        parsed_start = None
        parsed_end = None

        try:
            if start_at:
                parsed_start = datetime.fromisoformat(start_at)

                if timezone.is_naive(parsed_start):
                    parsed_start = timezone.make_aware(parsed_start)

        except ValueError:
            errors.append("Invalid start date and time.")

        try:
            if end_at:
                parsed_end = datetime.fromisoformat(end_at)

                if timezone.is_naive(parsed_end):
                    parsed_end = timezone.make_aware(parsed_end)

        except ValueError:
            errors.append("Invalid end date and time.")

        if parsed_start and parsed_end and parsed_end < parsed_start:
            errors.append("End date cannot be earlier than start date.")

        if errors:
            for error in errors:
                messages.error(request, error)

        else:
            payload = {
                "schedule_name": schedule_name,
                "frequency": frequency,
                "start_at": parsed_start.isoformat(),
                "end_at": (
                    parsed_end.isoformat() if parsed_end else None
                ),
                "notes": notes or None,
            }

            response = api_request(
                "PATCH",
                f"/audit-schedules/{schedule_id}",
                token=token,
                data=payload,
            )

            if response is None:
                messages.error(request, "Unable to connect to the API.")

            elif response.status_code == 401:
                request.session.flush()
                return redirect("login")

            elif response.status_code == 200:
                messages.success(
                    request,
                    "Schedule updated successfully.",
                )
                return redirect(
                    "schedule_detail",
                    schedule_id=schedule_id,
                )

            else:
                try:
                    detail = response.json().get(
                        "detail",
                        "Unable to update schedule.",
                    )
                except (ValueError, AttributeError):
                    detail = "Unable to update schedule."

                messages.error(request, detail)

        schedule["schedule_name"] = schedule_name
        schedule["frequency"] = frequency
        schedule["notes"] = notes

        start_value = start_at
        end_value = end_at

    else:
        start_value = format_datetime(schedule.get("start_at"))
        end_value = format_datetime(schedule.get("end_at"))

    context = {
        "schedule": schedule,
        "start_value": start_value,
        "end_value": end_value,
    }

    return render(
        request,
        "hos_schedule_ui/schedule_update.html",
        context,
    )


@role_required(*WRITE_ROLES)
def schedule_status_update_view(request, schedule_id):
    if request.method != "POST":
        return redirect(
            "schedule_detail",
            schedule_id=schedule_id,
        )

    token = request.session.get("access_token")

    status_value = request.POST.get(
        "is_active",
        "",
    ).strip().lower()

    if status_value not in ("true", "false"):
        messages.error(request, "Invalid schedule status.")
        return redirect(
            "schedule_detail",
            schedule_id=schedule_id,
        )

    payload = {
        "is_active": status_value == "true",
    }

    response = api_request(
        "PATCH",
        f"/audit-schedules/{schedule_id}/status",
        token=token,
        data=payload,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")

    elif response.status_code == 401:
        request.session.flush()
        return redirect("login")

    elif response.status_code == 200:
        messages.success(
            request,
            "Schedule status updated successfully.",
        )

    else:
        try:
            detail = response.json().get(
                "detail",
                "Unable to update schedule status.",
            )
        except (ValueError, AttributeError):
            detail = "Unable to update schedule status."

        messages.error(request, detail)

    return redirect(
        "schedule_detail",
        schedule_id=schedule_id,
    )


@role_required(*READ_ROLES)
def schedule_execution_history_view(request, schedule_id):
    token = request.session.get("access_token")

    schedule_response = api_request(
        "GET",
        f"/audit-schedules/{schedule_id}",
        token=token,
    )

    if schedule_response is None:
        messages.error(request, "Unable to connect to the API.")
        return redirect("schedule_list")

    if schedule_response.status_code == 401:
        request.session.flush()
        return redirect("login")

    if schedule_response.status_code != 200:
        messages.error(request, "Unable to load schedule details.")
        return redirect("schedule_list")

    schedule = schedule_response.json()

    response = api_request(
        "GET",
        f"/audit-schedules/{schedule_id}/executions",
        token=token,
    )

    if response is None:
        executions = []
        error = "Unable to connect to the API."

    elif response.status_code == 401:
        request.session.flush()
        return redirect("login")

    elif response.status_code == 200:
        result = response.json()
        executions = (
            result
            if isinstance(result, list)
            else result.get("data", [])
        )
        error = None

    else:
        executions = []

        try:
            error = response.json().get(
                "detail",
                "Unable to load execution history.",
            )
        except (ValueError, AttributeError):
            error = "Unable to load execution history."

    return render(
        request,
        "hos_schedule_ui/schedule_execution_history.html",
        {
            "schedule": schedule,
            "executions": executions,
            "error": error,
        },
    )


@role_required(*WRITE_ROLES)
def schedule_delete_view(request, schedule_id):
    if request.method != "POST":
        return redirect(
            "schedule_detail",
            schedule_id=schedule_id,
        )

    token = request.session.get("access_token")

    response = api_request(
        "DELETE",
        f"/audit-schedules/{schedule_id}",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")

    elif response.status_code == 401:
        request.session.flush()
        return redirect("login")

    elif response.status_code == 204:
        messages.success(
            request,
            "Schedule deleted successfully.",
        )
        return redirect("schedule_list")

    else:
        try:
            detail = response.json().get(
                "detail",
                "Unable to delete schedule.",
            )
        except (ValueError, AttributeError):
            detail = "Unable to delete schedule."

        messages.error(request, detail)

    return redirect(
        "schedule_detail",
        schedule_id=schedule_id,
    )
