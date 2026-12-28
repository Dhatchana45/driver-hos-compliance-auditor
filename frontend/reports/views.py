
from django.http import HttpResponse
from django.shortcuts import redirect, render

from accounts.api_client import api_request
from accounts.permissions import role_required


REPORT_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
    "DRIVER",
)


@role_required(*REPORT_ROLES)
def reports_dashboard_view(request):
    token = request.session.get("access_token")
    current_role = request.current_api_user.get("role")

    analytics = None
    error = None
    driver_id = request.GET.get("analytics_driver_id", "").strip()

    if driver_id:
        if not driver_id.isdigit() or int(driver_id) <= 0:
            error = "Please enter a valid Driver ID."

        else:
            response = api_request(
                "GET",
                f"/hos/drivers/{driver_id}/analytics",
                token=token,
            )

            if response is None:
                error = "Unable to connect to the API."

            elif response.status_code == 200:
                analytics = response.json()

            elif response.status_code == 401:
                request.session.flush()
                return redirect("login")

            elif response.status_code == 403:
                error = (
                    "You do not have permission to access "
                    "this driver's analytics."
                )

            else:
                error = response.text

    return render(
        request,
        "reports/reports_dashboard.html",
        {
            "analytics": analytics,
            "error": error,
            "driver_id": driver_id,
            "is_driver": current_role == "DRIVER",
        },
    )


@role_required(*REPORT_ROLES)
def reports_download_view(request):
    if request.method != "GET":
        return HttpResponse(
            "Method not allowed.",
            status=405,
        )

    token = request.session.get("access_token")

    driver_id = request.GET.get("driver_id", "").strip()
    audit_id = request.GET.get("audit_id", "").strip()
    report_type = request.GET.get("report_type", "").strip()
    file_format = request.GET.get("file_format", "").strip().lower()

    if not driver_id.isdigit() or int(driver_id) <= 0:
        return HttpResponse("Invalid Driver ID.", status=400)

    if report_type == "analytics":
        if file_format not in ("pdf", "csv", "excel"):
            return HttpResponse("Invalid format.", status=400)

        endpoint = (
            f"/hos/drivers/{driver_id}/analytics/export/{file_format}"
        )

    elif report_type == "audit":
        if not audit_id.isdigit() or int(audit_id) <= 0:
            return HttpResponse("Invalid Audit ID.", status=400)

        if file_format not in ("pdf", "csv"):
            return HttpResponse("Invalid audit format.", status=400)

        endpoint = (
            f"/hos/drivers/{driver_id}/audits/"
            f"{audit_id}/export/{file_format}"
        )

    elif report_type == "investigation":
        if not audit_id.isdigit() or int(audit_id) <= 0:
            return HttpResponse("Invalid Audit ID.", status=400)

        if file_format not in ("pdf", "csv", "excel"):
            return HttpResponse(
                "Invalid investigation format.",
                status=400,
            )

        endpoint = (
            f"/hos/drivers/{driver_id}/audits/"
            f"{audit_id}/investigation/export/{file_format}"
        )

    else:
        return HttpResponse("Invalid report type.", status=400)

    response = api_request(
        "GET",
        endpoint,
        token=token,
    )

    if response is None:
        return HttpResponse(
            "Unable to connect to the API.",
            status=503,
        )

    if response.status_code == 401:
        request.session.flush()
        return redirect("login")

    if response.status_code == 403:
        return HttpResponse(
            "You do not have permission to access this report.",
            status=403,
        )

    if response.status_code != 200:
        return HttpResponse(
            f"Report generation failed: {response.text}",
            status=response.status_code,
        )

    content_types = {
        "pdf": "application/pdf",
        "csv": "text/csv",
        "excel": (
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    }

    extensions = {
        "pdf": "pdf",
        "csv": "csv",
        "excel": "xlsx",
    }

    filename = f"hos_{report_type}_{driver_id}"

    if audit_id:
        filename += f"_audit_{audit_id}"

    filename += f".{extensions[file_format]}"

    download_response = HttpResponse(
        response.content,
        content_type=content_types[file_format],
    )

    download_response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    return download_response
