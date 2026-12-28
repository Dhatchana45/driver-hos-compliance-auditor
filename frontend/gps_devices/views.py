
from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.api_client import api_request
from accounts.permissions import role_required


STAFF_READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)

STAFF_MANAGE_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
)


def handle_api_error(request, response, fallback):
    if response is None:
        messages.error(request, "Unable to connect to the API.")
        return False

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return "login"

    try:
        detail = response.json().get("detail", fallback)
    except (ValueError, AttributeError):
        detail = fallback

    messages.error(request, str(detail))
    return False


@role_required(*STAFF_READ_ROLES)
def gps_device_list_view(request):
    token = request.session.get("access_token")

    params = {
        "search": request.GET.get("search", ""),
        "is_active": request.GET.get("is_active", ""),
        "page": request.GET.get("page", 1),
        "page_size": 20,
    }
    params = {key: value for key, value in params.items() if value != ""}

    response = api_request(
        "GET",
        "/gps-devices/",
        token=token,
        params=params,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")
        return render(
            request,
            "gps_devices/gps_device_list.html",
            {"devices": [], "filters": request.GET},
        )

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load GPS devices.")
        return render(
            request,
            "gps_devices/gps_device_list.html",
            {"devices": [], "filters": request.GET},
        )

    result = response.json()

    return render(
        request,
        "gps_devices/gps_device_list.html",
        {
            "devices": result.get("data", []),
            "pagination": result,
            "filters": request.GET,
        },
    )


@role_required(*STAFF_MANAGE_ROLES)
def gps_device_create_view(request):
    token = request.session.get("access_token")

    if request.method == "POST":
        payload = {
            "device_name": request.POST.get("device_name", "").strip(),
            "device_identifier": request.POST.get(
                "device_identifier", ""
            ).strip().upper(),
            "manufacturer": request.POST.get("manufacturer", "").strip() or None,
            "model": request.POST.get("model", "").strip() or None,
            "vehicle_number": request.POST.get("vehicle_number", "").strip().upper(),
        }

        response = api_request(
            "POST",
            "/gps-devices/",
            token=token,
            data=payload,
        )

        if response is not None and response.status_code == 201:
            try:
                result = response.json()
            except ValueError:
                messages.error(
                    request,
                    "Device registered, but the provisioning response was invalid.",
                )
                return redirect("gps_device_list")

            device_token = result.get("device_token")

            if not device_token:
                messages.warning(
                    request,
                    "Device registered, but no provisioning token was returned.",
                )
                return redirect("gps_device_list")

            messages.success(
                request,
                "GPS device registered successfully. Copy its token now.",
            )

            return render(
                request,
                "gps_devices/gps_device_provision.html",
                {
                    "device": result,
                    "device_token": device_token,
                },
            )

        result = handle_api_error(
            request, response, "Unable to register GPS device."
        )

        if result == "login":
            return redirect("login")

    return render(
        request,
        "gps_devices/gps_device_form.html",
        {
            "page_title": "Register GPS Device",
            "button_text": "Register Device",
        },
    )


@role_required(*STAFF_MANAGE_ROLES)
def gps_device_edit_view(request, device_id):
    token = request.session.get("access_token")

    if request.method == "POST":
        payload = {
            "device_name": request.POST.get("device_name", "").strip(),
            "manufacturer": request.POST.get("manufacturer", "").strip() or None,
            "model": request.POST.get("model", "").strip() or None,
            "vehicle_number": request.POST.get("vehicle_number", "").strip(),
        }

        response = api_request(
            "PATCH",
            f"/gps-devices/{device_id}",
            token=token,
            data=payload,
        )

        if response is not None and response.status_code == 200:
            messages.success(request, "GPS device updated successfully.")
            return redirect("gps_device_list")

        result = handle_api_error(
            request, response, "Unable to update GPS device."
        )
        if result == "login":
            return redirect("login")

    response = api_request(
        "GET",
        f"/gps-devices/{device_id}",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")
        return redirect("gps_device_list")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load GPS device details.")
        return redirect("gps_device_list")

    return render(
        request,
        "gps_devices/gps_device_form.html",
        {
            "page_title": "Edit GPS Device",
            "button_text": "Save Changes",
            "device": response.json(),
        },
    )


@role_required(*STAFF_MANAGE_ROLES)
def gps_device_status_view(request, device_id):
    if request.method != "POST":
        return redirect("gps_device_list")

    token = request.session.get("access_token")
    is_active = request.POST.get("is_active")

    if is_active not in ("true", "false"):
        messages.error(request, "Invalid GPS device status.")
        return redirect("gps_device_list")

    response = api_request(
        "PATCH",
        f"/gps-devices/{device_id}/status",
        token=token,
        data={"is_active": is_active == "true"},
    )

    if response is not None and response.status_code == 200:
        messages.success(request, "GPS device status updated successfully.")
        return redirect("gps_device_list")

    result = handle_api_error(
        request, response, "Unable to update GPS device status."
    )
    if result == "login":
        return redirect("login")

    return redirect("gps_device_list")
