
from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.api_client import api_request
from accounts.permissions import role_required


def driver_signup_view(request):
    if request.method == "POST":
        data = {
            "full_name": request.POST.get("full_name", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "phone": request.POST.get("phone", "").strip(),
            "password": request.POST.get("password", ""),
            "driving_license_number": request.POST.get(
                "driving_license_number", ""
            ).strip(),
            "license_expiry_date": request.POST.get(
                "license_expiry_date"
            ),
            "carrier_id": request.POST.get("carrier_id") or None,
            "cycle_type": request.POST.get("cycle_type"),
            "timezone": request.POST.get("timezone", "").strip(),
        }

        response = api_request(
            "POST",
            "/driver-registrations/",
            data=data,
        )

        if response is None:
            messages.error(request, "Unable to connect to API server.")
        elif response.status_code == 201:
            messages.success(
                request,
                "Registration submitted successfully. Await admin approval.",
            )
            return redirect("driver_signup")
        else:
            try:
                error = response.json().get("detail", "Registration failed.")
            except ValueError:
                error = "Registration failed."
            messages.error(request, error)

    carriers_response = api_request("GET", "/carriers/")

    carriers = []
    if carriers_response and carriers_response.status_code == 200:
        result = carriers_response.json()
        carriers = (
            result if isinstance(result, list)
            else result.get("data", [])
        )

    return render(
        request,
        "driver_registrations/driver_signup.html",
        {"carriers": carriers},
    )


@role_required("ADMIN")
def registration_list_view(request):
    token = request.session.get("access_token")

    params = {
        "page": request.GET.get("page", 1),
        "page_size": 10,
    }

    registration_status = request.GET.get("registration_status")
    if registration_status:
        params["registration_status"] = registration_status

    response = api_request(
        "GET",
        "/driver-registrations/",
        token=token,
        params=params,
    )

    if response is None:
        messages.error(request, "Unable to connect to API server.")
        return render(
            request,
            "driver_registrations/registration_list.html",
            {"registrations": [], "pagination": {}},
        )

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load registrations.")
        return render(
            request,
            "driver_registrations/registration_list.html",
            {"registrations": [], "pagination": {}},
        )

    result = response.json()

    return render(
        request,
        "driver_registrations/registration_list.html",
        {
            "registrations": result.get("data", []),
            "pagination": result,
            "selected_status": registration_status or "",
        },
    )


@role_required("ADMIN")
def registration_detail_view(request, registration_id):
    token = request.session.get("access_token")

    response = api_request(
        "GET",
        f"/driver-registrations/{registration_id}",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to API server.")
        return redirect("registration_list")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Registration not found.")
        return redirect("registration_list")

    return render(
        request,
        "driver_registrations/registration_detail.html",
        {"registration": response.json()},
    )


@role_required("ADMIN")
def registration_review_view(request, registration_id):
    token = request.session.get("access_token")

    if request.method != "POST":
        return redirect(
            "registration_detail",
            registration_id=registration_id,
        )

    data = {
        "status": request.POST.get("status"),
        "rejection_reason": (
            request.POST.get("rejection_reason", "").strip() or None
        ),
    }

    response = api_request(
        "PATCH",
        f"/driver-registrations/{registration_id}/review",
        token=token,
        data=data,
    )

    if response is None:
        messages.error(request, "Unable to connect to API server.")
    elif response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")
    elif response.status_code == 200:
        messages.success(request, "Registration reviewed successfully.")
    else:
        try:
            error = response.json().get("detail", "Review failed.")
        except ValueError:
            error = "Review failed."
        messages.error(request, error)

    return redirect(
        "registration_detail",
        registration_id=registration_id,
    )
