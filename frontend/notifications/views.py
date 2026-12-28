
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

MARK_READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
)

MANAGE_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
)

@role_required(*READ_ROLES)
def notification_list_view(request):
    token = request.session.get("access_token")

    params = {
        "page": request.GET.get("page", 1),
        "page_size": request.GET.get("page_size", 20),
    }

    for field in ["notification_type", "severity", "driver_id"]:
        value = request.GET.get(field, "").strip()
        if value:
            params[field] = value

    is_read = request.GET.get("is_read", "")
    if is_read in ["true", "false"]:
        params["is_read"] = is_read

    response = api_request(
        "GET",
        "/notifications/",
        token=token,
        params=params,
    )

    notifications = None
    pagination = None
    error = None

    if response is None:
        error = "Unable to connect to the API."

    elif response.status_code == 200:
        result = response.json()
        notifications = result.get("data", [])
        pagination = result

    elif response.status_code == 401:
        request.session.flush()
        return redirect("login")

    elif response.status_code == 403:
        error = "You do not have permission to view these notifications."

    else:
        error = response.text

    current_role = request.current_api_user.get("role")

    return render(
        request,
        "notifications/notification_list.html",
        {
            "notifications": notifications,
            "pagination": pagination,
            "error": error,
            "filters": request.GET,
            "can_mark_read": current_role in MARK_READ_ROLES,
            "can_mark_all_read": current_role in MANAGE_ROLES,
        },
    )

@role_required(*READ_ROLES)
def notification_detail_view(request, notification_id):
    token = request.session.get("access_token")

    response = api_request(
        "GET",
        f"/notifications/{notification_id}",
        token=token,
    )

    notification = None
    error = None

    if response is None:
        error = "Unable to connect to the API."

    elif response.status_code == 200:
        notification = response.json()

    elif response.status_code == 401:
        request.session.flush()
        return redirect("login")

    elif response.status_code == 403:
        error = "You do not have permission to view this notification."

    else:
        error = response.text

    return render(
        request,
        "notifications/notification_detail.html",
        {
            "notification": notification,
            "error": error,
            "can_mark_read": (
                request.current_api_user.get("role") in MARK_READ_ROLES
            ),
        },
    )

@role_required(*MARK_READ_ROLES)
def mark_notification_read_view(request, notification_id):
    if request.method != "POST":
        return redirect("notification_list")

    token = request.session.get("access_token")

    response = api_request(
        "PATCH",
        f"/notifications/{notification_id}/read",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")

    elif response.status_code == 200:
        messages.success(request, "Notification marked as read.")

    elif response.status_code == 401:
        request.session.flush()
        return redirect("login")

    elif response.status_code == 403:
        messages.error(
            request,
            "You do not have permission to update this notification.",
        )

    else:
        messages.error(request, response.text)

    return redirect("notification_list")

@role_required(*MANAGE_ROLES)
def mark_all_notifications_read_view(request):
    if request.method != "POST":
        return redirect("notification_list")

    token = request.session.get("access_token")

    response = api_request(
        "PATCH",
        "/notifications/read-all",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")

    elif response.status_code == 200:
        result = response.json()
        messages.success(
            request,
            f"Successfully marked {result.get('updated_count', 0)} notifications as read.",
        )

    elif response.status_code == 401:
        request.session.flush()
        return redirect("login")

    else:
        messages.error(request, response.text)

    return redirect("notification_list")