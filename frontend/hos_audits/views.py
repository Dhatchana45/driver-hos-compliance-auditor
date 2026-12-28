
from datetime import datetime, timezone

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

WRITE_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
)


@role_required(*READ_ROLES)
def hos_audit_list_view(request):
    token = request.session.get("access_token")
    user_role = request.current_api_user.get("role")

    audits = None
    error = None
    pagination = {}

    filters = {
        "driver_id": request.GET.get("driver_id", "").strip(),
        "start_date": request.GET.get("start_date", "").strip(),
        "end_date": request.GET.get("end_date", "").strip(),
        "overall_status": request.GET.get("overall_status", "").strip(),
        "page": request.GET.get("page", "1").strip(),
        "page_size": request.GET.get("page_size", "20").strip(),
        "sort_by": request.GET.get("sort_by", "audit_ended_at").strip(),
        "sort_order": request.GET.get("sort_order", "desc").strip(),
    }

    if filters["driver_id"]:
        if not filters["driver_id"].isdigit() or int(filters["driver_id"]) < 1:
            error = "Please enter a valid driver ID."
        else:
            try:
                page = max(1, int(filters["page"]))
                page_size = min(100, max(1, int(filters["page_size"])))
            except ValueError:
                page, page_size = 1, 20

            params = {
                "page": page,
                "page_size": page_size,
                "sort_by": filters["sort_by"],
                "sort_order": filters["sort_order"],
            }

            if filters["start_date"]:
                params["start_date"] = (
                    f"{filters['start_date']}T00:00:00+00:00"
                )

            if filters["end_date"]:
                params["end_date"] = (
                    f"{filters['end_date']}T23:59:59.999999+00:00"
                )

            if filters["overall_status"]:
                params["overall_status"] = filters["overall_status"]

            response = api_request(
                "GET",
                f"/hos/audits/{filters['driver_id']}",
                token=token,
                params=params,
            )

            if response is None:
                error = "Unable to connect to the audit service."

            elif response.status_code == 200:
                data = response.json()
                audits = data.get("audits", [])

                pagination = {
                    "total_audits": data.get("total_audits", 0),
                    "total_pages": data.get("total_pages", 1),
                    "page": data.get("page", page),
                    "page_size": data.get("page_size", page_size),
                }

            elif response.status_code == 401:
                request.session.flush()
                return redirect("login")

            elif response.status_code == 403:
                error = "You do not have permission to view these audit records."

            else:
                error = (
                    f"Unable to retrieve audit history. "
                    f"API status: {response.status_code}. "
                    f"Details: {response.text}"
                )

    return render(
        request,
        "hos_audits/hos_audit_list.html",
        {
            "audits": audits,
            "error": error,
            "filters": filters,
            "pagination": pagination,
            "valid_statuses": [
                "COMPLIANT",
                "VIOLATION",
                "INDETERMINATE",
            ],
            "user_role": user_role,
            "can_create_audit": user_role in WRITE_ROLES,
        },
    )


@role_required(*WRITE_ROLES)
def hos_audit_create_view(request):
    token = request.session.get("access_token")
    error = None

    if request.method == "POST":
        driver_id = request.POST.get("driver_id", "").strip()

        if not driver_id.isdigit() or int(driver_id) < 1:
            error = "Please enter a valid driver ID."

        else:
            as_of = datetime.now(timezone.utc).isoformat()

            response = api_request(
                "POST",
                f"/hos/audit/{driver_id}",
                token=token,
                params={"as_of": as_of},
            )

            if response is None:
                error = "Unable to connect to the audit service."

            elif response.status_code in (200, 201):
                messages.success(
                    request,
                    "HOS audit created successfully.",
                )
                return redirect(f"/hos-audits/?driver_id={driver_id}")

            elif response.status_code == 401:
                request.session.flush()
                return redirect("login")

            else:
                error = (
                    f"Unable to create the HOS audit. "
                    f"API status: {response.status_code}. "
                    f"Details: {response.text}"
                )

    return render(
        request,
        "hos_audits/hos_audit_create.html",
        {"error": error},
    )


@role_required(*READ_ROLES)
def hos_audit_detail_view(request, driver_id, audit_id):
    token = request.session.get("access_token")

    response = api_request(
        "GET",
        f"/hos/audits/{driver_id}/{audit_id}",
        token=token,
    )

    if response is None:
        return render(
            request,
            "hos_audits/hos_audit_detail.html",
            {
                "error": "Unable to connect to the audit service.",
                "audit": None,
            },
        )

    if response.status_code == 401:
        request.session.flush()
        return redirect("login")

    if response.status_code == 403:
        error = "You do not have permission to view this audit."
        audit = None

    elif response.status_code == 404:
        error = "Audit record not found."
        audit = None

    elif response.status_code == 200:
        audit = response.json()
        error = None

    else:
        audit = None
        error = (
            f"Unable to retrieve audit details. "
            f"API status: {response.status_code}. "
            f"Details: {response.text}"
        )

    return render(
        request,
        "hos_audits/hos_audit_detail.html",
        {
            "audit": audit,
            "error": error,
        },
    )
