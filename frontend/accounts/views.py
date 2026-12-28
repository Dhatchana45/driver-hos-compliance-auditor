
import json
from collections import defaultdict
from datetime import datetime, date, time, timezone

from django.shortcuts import render, redirect
from django.contrib import messages
from .permissions import role_required
from .api_client import api_request


def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        response = api_request(
            method="POST",
            endpoint="/auth/login",
            data={
                "username": email,
                "password": password,
            },
            form_data=True,
        )

        if response is None:
            messages.error(request, "Unable to connect to the server.")
            return render(request, "accounts/login.html")

        if response.status_code == 200:
            token = response.json().get("access_token")

            if token:
                request.session.flush()
                request.session["access_token"] = token
                return redirect("dashboard")

        messages.error(request, "Invalid email or password.")

    return render(request, "accounts/login.html")

def logout_view(request):
    request.session.flush()
    return redirect("login")


def dashboard_view(request):
    token = request.session.get("access_token")

    if not token:
        return redirect("login")

    response = api_request(
        "GET",
        "/auth/me",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API server.")
        return redirect("login")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load your profile.")
        return redirect("login")

    user = response.json()

        # Store verified user details for frontend navigation and templates.
    request.session["role"] = user.get("role")
    request.session["user_id"] = user.get("id")
    request.session["email"] = user.get("email")

    # Read dashboard filters.
    selected_driver = request.GET.get("driver_id", "all")
    selected_status = request.GET.get("overall_status", "all")
    start_date = request.GET.get("start_date", "").strip()
    end_date = request.GET.get("end_date", "").strip()

    valid_statuses = [
        "COMPLIANT",
        "VIOLATION",
        "INDETERMINATE",
    ]

    if selected_status not in ["all"] + valid_statuses:
        selected_status = "all"

    if selected_driver != "all":
        if not selected_driver.isdigit() or int(selected_driver) <= 0:
            selected_driver = "all"

    # Validate date inputs.
    try:
        parsed_start = date.fromisoformat(start_date) if start_date else None
        parsed_end = date.fromisoformat(end_date) if end_date else None

        if parsed_start and parsed_end and parsed_start > parsed_end:
            raise ValueError("Start date cannot be later than end date.")

    except ValueError:
        messages.error(request, "Please provide a valid date range.")
        start_date = ""
        end_date = ""
        parsed_start = None
        parsed_end = None

    stats = {
        "total_drivers": "—",
        "total_audits": "—",
        "total_violations": "—",
        "pending_notifications": "—",
    }

    audit_status_counts = {
        "COMPLIANT": 0,
        "VIOLATION": 0,
        "INDETERMINATE": 0,
    }

    monthly_violations = defaultdict(int)

    driver_labels = []
    driver_compliant = []
    driver_violations = []
    driver_indeterminate = []

    # Retrieve all driver pages.
    drivers = []
    drivers_complete = False

    drivers_response = api_request(
        "GET",
        "/drivers/",
        token=token,
        params={"page": 1, "page_size": 100},
    )

    if drivers_response and drivers_response.status_code == 200:
        drivers_data = drivers_response.json()

        stats["total_drivers"] = drivers_data.get("total_records", 0)
        drivers.extend(drivers_data.get("data", []))

        total_driver_pages = drivers_data.get("total_pages", 1)
        drivers_complete = True

        for page in range(2, total_driver_pages + 1):
            page_response = api_request(
                "GET",
                "/drivers/",
                token=token,
                params={"page": page, "page_size": 100},
            )

            if not page_response or page_response.status_code != 200:
                drivers_complete = False
                break

            drivers.extend(page_response.json().get("data", []))

    # Prepare audit-history filters.
    audit_params = {
        "page": 1,
        "page_size": 100,
    }

    if selected_status != "all":
        audit_params["overall_status"] = selected_status

    if parsed_start:
        audit_params["start_date"] = datetime.combine(
            parsed_start,
            time.min,
            tzinfo=timezone.utc,
        ).isoformat()

    if parsed_end:
        audit_params["end_date"] = datetime.combine(
            parsed_end,
            time.max,
            tzinfo=timezone.utc,
        ).isoformat()

    # Select drivers.
    if selected_driver == "all":
        selected_drivers = drivers
    else:
        selected_drivers = [
            driver
            for driver in drivers
            if str(driver.get("id")) == selected_driver
        ]

        if not selected_drivers:
            messages.warning(request, "Selected driver was not found.")

    total_audits = 0
    total_violations = 0
    audit_data_complete = drivers_complete

    # Retrieve filtered audit history.
    if drivers_complete:
        for driver in selected_drivers:
            driver_id = driver.get("id")

            if not driver_id:
                audit_data_complete = False
                continue

            driver_audits = []

            first_page = api_request(
                "GET",
                f"/hos/audits/{driver_id}",
                token=token,
                params=audit_params,
            )

            if not first_page or first_page.status_code != 200:
                audit_data_complete = False
                continue

            audit_result = first_page.json()

            driver_audits.extend(audit_result.get("audits", []))
            total_audits += audit_result.get("total_audits", 0)

            total_pages = audit_result.get("total_pages", 0)

            for page in range(2, total_pages + 1):
                page_params = audit_params.copy()
                page_params["page"] = page

                page_response = api_request(
                    "GET",
                    f"/hos/audits/{driver_id}",
                    token=token,
                    params=page_params,
                )

                if not page_response or page_response.status_code != 200:
                    audit_data_complete = False
                    break

                driver_audits.extend(
                    page_response.json().get("audits", [])
                )

            # Aggregate driver-wise audit information.
            compliant = 0
            violations = 0
            indeterminate = 0

            for audit in driver_audits:
                status = audit.get("overall_status")

                if status in audit_status_counts:
                    audit_status_counts[status] += 1

                if status == "COMPLIANT":
                    compliant += 1
                elif status == "VIOLATION":
                    violations += 1
                elif status == "INDETERMINATE":
                    indeterminate += 1

                violation_count = audit.get("total_violations", 0) or 0
                total_violations += violation_count

                # Group violations by audit completion month.
                ended_at = audit.get("audit_ended_at")

                if ended_at and violation_count:
                    try:
                        audit_date = datetime.fromisoformat(
                            ended_at.replace("Z", "+00:00")
                        )

                        month_key = audit_date.strftime("%Y-%m")
                        monthly_violations[month_key] += violation_count

                    except (ValueError, TypeError):
                        pass

            driver_name = (
                driver.get("full_name")
                or driver.get("driver_code")
                or f"Driver {driver_id}"
            )

            driver_labels.append(driver_name)
            driver_compliant.append(compliant)
            driver_violations.append(violations)
            driver_indeterminate.append(indeterminate)

    # Update summary cards only when audit retrieval is complete.
    if audit_data_complete:
        stats["total_audits"] = total_audits
        stats["total_violations"] = total_violations

    # Retrieve unread notification count.
    notification_response = api_request(
        "GET",
        "/notifications/",
        token=token,
        params={
            "page": 1,
            "page_size": 1,
            "is_read": False,
        },
    )

    if notification_response and notification_response.status_code == 200:
        stats["pending_notifications"] = (
            notification_response.json().get("total_records", 0)
        )

    # Prepare chart data.
    sorted_months = sorted(monthly_violations.keys())

    chart_data = {
        "audit_status_labels": list(audit_status_counts.keys()),
        "audit_status_values": list(audit_status_counts.values()),
        "month_labels": sorted_months,
        "monthly_violation_values": [
            monthly_violations[month]
            for month in sorted_months
        ],
        "driver_labels": driver_labels,
        "driver_compliant": driver_compliant,
        "driver_violations": driver_violations,
        "driver_indeterminate": driver_indeterminate,
    }

    return render(
        request,
        "accounts/dashboard.html",
        {
            "user": user,
            "stats": stats,
            "chart_data": json.dumps(chart_data),
            "audit_data_complete": audit_data_complete,
            "drivers": drivers,
            "selected_driver": selected_driver,
            "selected_status": selected_status,
            "start_date": start_date,
            "end_date": end_date,
            "valid_statuses": valid_statuses,
        },
    )
ALL_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
    "DRIVER",
)


@role_required(*ALL_ROLES)
def profile_view(request):
    user = request.current_api_user

    return render(
        request,
        "accounts/profile.html",
        {"profile": user},
    )


@role_required(*ALL_ROLES)
def change_password_view(request):
    if request.method == "POST":
        token = request.session.get("access_token")

        response = api_request(
            method="POST",
            endpoint="/password/change",
            token=token,
            data={
                "current_password": request.POST.get(
                    "current_password", ""
                ),
                "new_password": request.POST.get(
                    "new_password", ""
                ),
                "confirm_password": request.POST.get(
                    "confirm_password", ""
                ),
            },
        )

        if response is None:
            messages.error(
                request,
                "Unable to connect to the API server.",
            )
        elif response.status_code == 200:
            request.session.flush()
            messages.success(
                request,
                "Password changed successfully. Please log in again.",
            )
            return redirect("login")
        else:
            try:
                error_data = response.json()
                detail = error_data.get(
                    "detail",
                    "Unable to change password.",
                )

                if isinstance(detail, list):
                    detail = " ".join(
                        item.get("msg", str(item))
                        if isinstance(item, dict)
                        else str(item)
                        for item in detail
                    )

                messages.error(request, str(detail))
            except (ValueError, AttributeError):
                messages.error(
                    request,
                    "Unable to change password. Please try again.",
                )

    return render(
        request,
        "accounts/change_password.html",
    )