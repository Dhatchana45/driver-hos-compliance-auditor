
from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.api_client import api_request
from accounts.permissions import role_required


REVIEW_STATUSES = [
    "PENDING",
    "IN_REVIEW",
    "APPROVED",
    "REJECTED",
    "ACTION_REQUIRED",
    "RESOLVED",
]

READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)

WRITE_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
)


@role_required(*READ_ROLES)
def audit_review_list_view(request):
    token = request.session.get("access_token")
    user_role = request.current_api_user.get("role")

    if not token:
        return redirect("login")

    review = None
    error = None

    audit_id = request.GET.get(
        "audit_id",
        request.POST.get("audit_id", ""),
    ).strip()

    if request.method == "POST":

        if user_role not in WRITE_ROLES:
            messages.error(
                request,
                "You have read-only access to audit reviews.",
            )
            return redirect(
                f"/audit-reviews/?audit_id={audit_id}"
            )

        action = request.POST.get("action", "").strip()
        actor_name = request.POST.get("actor_name", "").strip()

        if not audit_id.isdigit() or int(audit_id) < 1:
            error = "Please enter a valid audit ID."

        elif not actor_name:
            error = "Actor name is required."

        else:
            audit_id = int(audit_id)

            if action == "create":
                payload = {
                    "assigned_reviewer": request.POST.get(
                        "assigned_reviewer"
                    ) or None,
                    "findings": request.POST.get("findings") or None,
                    "reviewer_comments": request.POST.get(
                        "reviewer_comments"
                    ) or None,
                    "corrective_action_required": (
                        request.POST.get(
                            "corrective_action_required"
                        ) == "on"
                    ),
                    "corrective_action_description": (
                        request.POST.get(
                            "corrective_action_description"
                        ) or None
                    ),
                    "corrective_action_due_at": (
                        request.POST.get(
                            "corrective_action_due_at"
                        ) or None
                    ),
                    "actor_name": actor_name,
                    "comments": request.POST.get("comments") or None,
                }

                response = api_request(
                    "POST",
                    f"/hos/audit-reviews/{audit_id}/review",
                    token=token,
                    data=payload,
                )

            elif action == "update":
                payload = {
                    "assigned_reviewer": request.POST.get(
                        "assigned_reviewer"
                    ) or None,
                    "findings": request.POST.get("findings") or None,
                    "reviewer_comments": request.POST.get(
                        "reviewer_comments"
                    ) or None,
                    "corrective_action_required": (
                        request.POST.get(
                            "corrective_action_required"
                        ) == "on"
                    ),
                    "corrective_action_description": (
                        request.POST.get(
                            "corrective_action_description"
                        ) or None
                    ),
                    "corrective_action_due_at": (
                        request.POST.get(
                            "corrective_action_due_at"
                        ) or None
                    ),
                    "resolution_notes": (
                        request.POST.get("resolution_notes") or None
                    ),
                    "actor_name": actor_name,
                    "comments": request.POST.get("comments") or None,
                }

                response = api_request(
                    "PATCH",
                    f"/hos/audit-reviews/{audit_id}/review",
                    token=token,
                    data=payload,
                )

            elif action == "status":
                new_status = request.POST.get(
                    "new_status",
                    "",
                ).strip()

                if new_status not in REVIEW_STATUSES:
                    error = "Please select a valid review status."
                    response = None

                else:
                    payload = {
                        "new_status": new_status,
                        "actor_name": actor_name,
                        "comments": request.POST.get("comments") or None,
                    }

                    response = api_request(
                        "PATCH",
                        f"/hos/audit-reviews/{audit_id}/review/status",
                        token=token,
                        data=payload,
                    )

            else:
                error = "Invalid review operation."
                response = None

            if response is not None:
                if response.status_code in (200, 201):
                    messages.success(
                        request,
                        "Audit review operation completed successfully.",
                    )
                    return redirect(
                        f"/audit-reviews/?audit_id={audit_id}"
                    )

                elif response.status_code == 401:
                    request.session.flush()
                    return redirect("login")

                else:
                    try:
                        details = response.json().get(
                            "detail",
                            response.text,
                        )
                    except ValueError:
                        details = response.text

                    error = (
                        "Review operation failed. "
                        f"API status: {response.status_code}. "
                        f"Details: {details}"
                    )

    if audit_id and error is None:
        if not audit_id.isdigit() or int(audit_id) < 1:
            error = "Please enter a valid audit ID."

        else:
            response = api_request(
                "GET",
                f"/hos/audit-reviews/{audit_id}/review",
                token=token,
            )

            if response is None:
                error = "Unable to connect to the audit review service."

            elif response.status_code == 200:
                review = response.json()

            elif response.status_code == 404:
                error = (
                    "No review found for this audit. "
                    "You can create one."
                )

            elif response.status_code == 401:
                request.session.flush()
                return redirect("login")

            else:
                error = (
                    "Unable to retrieve the audit review. "
                    f"API status: {response.status_code}"
                )

    return render(
        request,
        "audit_reviews/audit_review_list.html",
        {
            "review": review,
            "error": error,
            "audit_id": audit_id,
            "review_statuses": REVIEW_STATUSES,
            "user_role": user_role,
            "can_manage_reviews": user_role in WRITE_ROLES,
        },
    )
