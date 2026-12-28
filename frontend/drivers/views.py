
from django.shortcuts import render, redirect
from django.contrib import messages

from accounts.api_client import api_request
from accounts.permissions import role_required

import json
from datetime import datetime, timezone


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


@role_required(*STAFF_READ_ROLES)
def driver_list_view(request):
    token = request.session.get("access_token")

    params = {
        "search": request.GET.get("search", ""),
        "carrier_name": request.GET.get("carrier_name", ""),
        "cycle_type": request.GET.get("cycle_type", ""),
        "is_active": request.GET.get("is_active", ""),
        "page": request.GET.get("page", "1"),
        "page_size": 20,
    }

    params = {
        key: value
        for key, value in params.items()
        if value != ""
    }

    response = api_request(
        method="GET",
        endpoint="/drivers/",
        token=token,
        params=params,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API server.")
        return render(request, "drivers/driver_list.html")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load drivers.")
        return render(request, "drivers/driver_list.html")

    result = response.json()

    return render(
        request,
        "drivers/driver_list.html",
        {
            "drivers": result.get("data", []),
            "pagination": result,
            "search": request.GET.get("search", ""),
            "carrier_name": request.GET.get("carrier_name", ""),
            "cycle_type": request.GET.get("cycle_type", ""),
            "is_active": request.GET.get("is_active", ""),
        },
    )


@role_required(*STAFF_MANAGE_ROLES)
def driver_create_view(request):
    token = request.session.get("access_token")

    if request.method == "POST":
        data = {
            "driver_code": request.POST.get("driver_code", "").strip(),
            "full_name": request.POST.get("full_name", "").strip(),
            "carrier_name": request.POST.get("carrier_name", "").strip(),
            "cycle_type": request.POST.get("cycle_type", "70_8"),
            "timezone": request.POST.get(
                "timezone",
                "America/Chicago",
            ).strip(),
        }

        response = api_request(
            method="POST",
            endpoint="/drivers/",
            token=token,
            data=data,
        )

        if response is None:
            messages.error(request, "Unable to connect to the API server.")

        elif response.status_code == 401:
            request.session.flush()
            messages.error(request, "Session expired. Please log in again.")
            return redirect("login")

        elif response.status_code == 201:
            messages.success(request, "Driver created successfully.")
            return redirect("driver_list")

        else:
            try:
                error = response.json().get(
                    "detail",
                    "Unable to create driver.",
                )
            except ValueError:
                error = "Unable to create driver."

            messages.error(request, error)

    return render(request, "drivers/driver_create.html")


@role_required(*STAFF_MANAGE_ROLES)
def driver_edit_view(request, driver_id):
    token = request.session.get("access_token")

    if request.method == "POST":
        data = {
            "driver_code": request.POST.get("driver_code", "").strip(),
            "full_name": request.POST.get("full_name", "").strip(),
            "carrier_name": request.POST.get("carrier_name", "").strip(),
            "cycle_type": request.POST.get("cycle_type", "70_8"),
            "timezone": request.POST.get(
                "timezone",
                "America/Chicago",
            ).strip(),
        }

        response = api_request(
            method="PATCH",
            endpoint=f"/drivers/{driver_id}",
            token=token,
            data=data,
        )

        if response is None:
            messages.error(request, "Unable to connect to the API server.")

        elif response.status_code == 401:
            request.session.flush()
            messages.error(request, "Session expired. Please log in again.")
            return redirect("login")

        elif response.status_code == 200:
            messages.success(request, "Driver updated successfully.")
            return redirect("driver_list")

        else:
            try:
                error = response.json().get(
                    "detail",
                    "Unable to update driver.",
                )
            except ValueError:
                error = "Unable to update driver."

            messages.error(request, error)

    response = api_request(
        method="GET",
        endpoint=f"/drivers/{driver_id}",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API server.")
        return redirect("driver_list")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load driver details.")
        return redirect("driver_list")

    return render(
        request,
        "drivers/driver_edit.html",
        {"driver": response.json()},
    )


@role_required(*STAFF_MANAGE_ROLES)
def driver_status_view(request, driver_id):
    token = request.session.get("access_token")

    if request.method != "POST":
        return redirect("driver_list")

    is_active = request.POST.get("is_active")

    if is_active not in ["true", "false"]:
        messages.error(request, "Invalid driver status.")
        return redirect("driver_list")

    response = api_request(
        method="PATCH",
        endpoint=f"/drivers/{driver_id}/status",
        token=token,
        params={"is_active": is_active},
    )

    if response is None:
        messages.error(request, "Unable to connect to the API server.")

    elif response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    elif response.status_code == 200:
        messages.success(
            request,
            "Driver status updated successfully.",
        )

    else:
        messages.error(request, "Unable to update driver status.")

    return redirect("driver_list")

@role_required("DRIVER")
def my_location_view(request):
    token = request.session.get("access_token")

    if request.method == "POST":
        try:
            latitude = float(request.POST.get("latitude"))
            longitude = float(request.POST.get("longitude"))
            accuracy = request.POST.get("accuracy_meters")
            speed = request.POST.get("speed_kmh")
            heading = request.POST.get("heading")

            data = {
                "latitude": latitude,
                "longitude": longitude,
                "accuracy_meters": float(accuracy) if accuracy else None,
                "speed_kmh": float(speed) if speed else None,
                "heading": float(heading) if heading else None,
                "network_type": request.POST.get("network_type") or None,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }

            response = api_request(
                method="POST",
                endpoint="/driver-locations/",
                token=token,
                data=data,
            )

            if response is None:
                messages.error(request, "Unable to connect to the API server.")

            elif response.status_code == 401:
                request.session.flush()
                messages.error(request, "Session expired. Please log in again.")
                return redirect("login")

            elif response.status_code == 201:
                messages.success(request, "Your GPS location was submitted successfully.")
                return redirect("my_location")

            else:
                try:
                    error = response.json().get("detail", "Unable to submit GPS location.")
                except ValueError:
                    error = "Unable to submit GPS location."

                messages.error(request, error)

        except (TypeError, ValueError):
            messages.error(request, "Invalid GPS coordinates received.")

    return render(request, "drivers/my_location.html")


@role_required(
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
    "DRIVER",
)
def driver_location_history_view(request):
    token = request.session.get("access_token")
    user = request.current_api_user
    role = user.get("role")

    drivers = []
    selected_driver = None
    locations = []
    error = None

    if role == "DRIVER":
        selected_driver = user.get("driver_id")

        if not selected_driver:
            messages.error(request, "No approved driver profile is linked to your account.")
            return redirect("dashboard")

    else:
        drivers_response = api_request(
            method="GET",
            endpoint="/drivers/",
            token=token,
            params={"page": 1, "page_size": 100},
        )

        if drivers_response is None:
            messages.error(request, "Unable to load drivers.")
            return redirect("dashboard")

        if drivers_response.status_code == 401:
            request.session.flush()
            messages.error(request, "Session expired. Please log in again.")
            return redirect("login")

        if drivers_response.status_code != 200:
            messages.error(request, "Unable to load drivers.")
            return redirect("dashboard")

        drivers = drivers_response.json().get("data", [])

        requested_driver = request.GET.get("driver_id", "")

        if requested_driver.isdigit():
            selected_driver = int(requested_driver)

    if selected_driver:
        response = api_request(
            method="GET",
            endpoint=f"/driver-locations/{selected_driver}",
            token=token,
            params={"limit": 500},
        )

        if response is None:
            error = "Unable to connect to the API server."

        elif response.status_code == 401:
            request.session.flush()
            messages.error(request, "Session expired. Please log in again.")
            return redirect("login")

        elif response.status_code == 200:
            locations = response.json().get("items", [])

        else:
            try:
                error = response.json().get("detail", "Unable to load location history.")
            except ValueError:
                error = "Unable to load location history."

    return render(
        request,
        "drivers/location_history.html",
        {
            "drivers": drivers,
            "selected_driver": selected_driver,
            "locations": locations,
            "locations_json": json.dumps(locations),
            "error": error,
            "is_driver": role == "DRIVER",
        },
    )
