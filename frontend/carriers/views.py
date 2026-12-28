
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


@role_required(*STAFF_READ_ROLES)
def carrier_list_view(request):
    token = request.session.get("access_token")

    params = {
        "search": request.GET.get("search", ""),
        "is_active": request.GET.get("is_active", ""),
        "page": request.GET.get("page", 1),
        "page_size": 20,
    }

    params = {
        key: value
        for key, value in params.items()
        if value != ""
    }

    response = api_request(
        "GET",
        "/carriers/",
        token=token,
        params=params,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")
        return render(request, "carriers/carrier_list.html")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load carriers.")
        return render(request, "carriers/carrier_list.html")

    result = response.json()

    return render(
        request,
        "carriers/carrier_list.html",
        {
            "carriers": result.get("data", []),
            "pagination": result,
            "filters": request.GET,
        },
    )


@role_required(*STAFF_MANAGE_ROLES)
def carrier_create_view(request):
    token = request.session.get("access_token")

    if request.method == "POST":
        payload = {
            "carrier_code": request.POST.get(
                "carrier_code", ""
            ).strip(),
            "carrier_name": request.POST.get(
                "carrier_name", ""
            ).strip(),
            "contact_person": request.POST.get(
                "contact_person", ""
            ).strip() or None,
            "email": request.POST.get(
                "email", ""
            ).strip() or None,
            "phone": request.POST.get(
                "phone", ""
            ).strip() or None,
            "address": request.POST.get(
                "address", ""
            ).strip() or None,
        }

        response = api_request(
            "POST",
            "/carriers/",
            token=token,
            data=payload,
        )

        if response is None:
            messages.error(request, "Unable to connect to the API.")

        elif response.status_code == 401:
            request.session.flush()
            messages.error(request, "Session expired. Please log in again.")
            return redirect("login")

        elif response.status_code == 201:
            messages.success(request, "Carrier created successfully.")
            return redirect("carrier_list")

        else:
            try:
                detail = response.json().get(
                    "detail",
                    "Unable to create carrier.",
                )
            except ValueError:
                detail = "Unable to create carrier."

            messages.error(request, str(detail))

    return render(request, "carriers/carrier_create.html")


@role_required(*STAFF_MANAGE_ROLES)
def carrier_edit_view(request, carrier_id):
    token = request.session.get("access_token")

    if request.method == "POST":
        payload = {
            "carrier_name": request.POST.get(
                "carrier_name", ""
            ).strip(),
            "contact_person": request.POST.get(
                "contact_person", ""
            ).strip() or None,
            "email": request.POST.get(
                "email", ""
            ).strip() or None,
            "phone": request.POST.get(
                "phone", ""
            ).strip() or None,
            "address": request.POST.get(
                "address", ""
            ).strip() or None,
        }

        response = api_request(
            "PATCH",
            f"/carriers/{carrier_id}",
            token=token,
            data=payload,
        )

        if response is None:
            messages.error(request, "Unable to connect to the API.")

        elif response.status_code == 401:
            request.session.flush()
            messages.error(request, "Session expired. Please log in again.")
            return redirect("login")

        elif response.status_code == 200:
            messages.success(request, "Carrier updated successfully.")
            return redirect("carrier_list")

        else:
            try:
                detail = response.json().get(
                    "detail",
                    "Unable to update carrier.",
                )
            except ValueError:
                detail = "Unable to update carrier."

            messages.error(request, str(detail))

    response = api_request(
        "GET",
        f"/carriers/{carrier_id}",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")
        return redirect("carrier_list")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load carrier details.")
        return redirect("carrier_list")

    return render(
        request,
        "carriers/carrier_edit.html",
        {"carrier": response.json()},
    )


@role_required(*STAFF_MANAGE_ROLES)
def carrier_status_view(request, carrier_id):
    token = request.session.get("access_token")

    if request.method != "POST":
        return redirect("carrier_list")

    is_active = request.POST.get("is_active")

    if is_active not in ("true", "false"):
        messages.error(request, "Invalid carrier status.")
        return redirect("carrier_list")

    response = api_request(
        "PATCH",
        f"/carriers/{carrier_id}/status",
        token=token,
        data={"is_active": is_active == "true"},
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")

    elif response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    elif response.status_code == 200:
        messages.success(
            request,
            "Carrier status updated successfully.",
        )

    else:
        try:
            detail = response.json().get(
                "detail",
                "Unable to update carrier status.",
            )
        except ValueError:
            detail = "Unable to update carrier status."

        messages.error(request, str(detail))

    return redirect("carrier_list")
