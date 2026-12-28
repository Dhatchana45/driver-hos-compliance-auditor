
from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.api_client import api_request
from accounts.permissions import role_required


EVIDENCE_READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)

EVIDENCE_MANAGE_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
)

EVIDENCE_VERIFY_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
)


@role_required(*EVIDENCE_READ_ROLES)
def evidence_list_view(request):
    token = request.session.get("access_token")

    params = {
        "search": request.GET.get("search", ""),
        "audit_id": request.GET.get("audit_id", ""),
        "evidence_type": request.GET.get("evidence_type", ""),
        "verification_status": request.GET.get(
            "verification_status", ""
        ),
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
        "/evidence/",
        token=token,
        params=params,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")
        return render(request, "evidence/evidence_list.html")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load evidence.")
        return render(request, "evidence/evidence_list.html")

    result = response.json()

    return render(
        request,
        "evidence/evidence_list.html",
        {
            "evidence_items": result.get("data", []),
            "pagination": result,
            "filters": request.GET,
            "can_manage_evidence": request.current_api_user.get("role") in EVIDENCE_MANAGE_ROLES,
"can_verify_evidence": request.current_api_user.get("role") in EVIDENCE_VERIFY_ROLES,
        },
    )


@role_required(*EVIDENCE_MANAGE_ROLES)
def evidence_create_view(request):
    token = request.session.get("access_token")

    if request.method == "POST":
        payload = {
            "audit_id": request.POST.get("audit_id"),
            "evidence_type": request.POST.get("evidence_type"),
            "evidence_name": request.POST.get(
                "evidence_name", ""
            ).strip(),
            "source": request.POST.get("source", "").strip() or None,
            "reference_number": request.POST.get(
                "reference_number", ""
            ).strip() or None,
            "file_path": request.POST.get(
                "file_path", ""
            ).strip() or None,
            "description": request.POST.get(
                "description", ""
            ).strip() or None,
        }

        response = api_request(
            "POST",
            "/evidence/",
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
            messages.success(request, "Evidence created successfully.")
            return redirect("evidence_list")

        else:
            try:
                detail = response.json().get(
                    "detail",
                    "Unable to create evidence.",
                )
            except ValueError:
                detail = "Unable to create evidence."

            messages.error(request, str(detail))

    return render(request, "evidence/evidence_create.html")


@role_required(*EVIDENCE_MANAGE_ROLES)
def evidence_edit_view(request, evidence_id):
    token = request.session.get("access_token")

    if request.method == "POST":
        payload = {
            "evidence_type": request.POST.get("evidence_type"),
            "evidence_name": request.POST.get(
                "evidence_name", ""
            ).strip(),
            "source": request.POST.get("source", "").strip() or None,
            "reference_number": request.POST.get(
                "reference_number", ""
            ).strip() or None,
            "file_path": request.POST.get(
                "file_path", ""
            ).strip() or None,
            "description": request.POST.get(
                "description", ""
            ).strip() or None,
        }

        response = api_request(
            "PATCH",
            f"/evidence/{evidence_id}",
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
            messages.success(request, "Evidence updated successfully.")
            return redirect("evidence_list")

        else:
            try:
                detail = response.json().get(
                    "detail",
                    "Unable to update evidence.",
                )
            except ValueError:
                detail = "Unable to update evidence."

            messages.error(request, str(detail))

    response = api_request(
        "GET",
        f"/evidence/{evidence_id}",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")
        return redirect("evidence_list")

    if response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    if response.status_code != 200:
        messages.error(request, "Unable to load evidence details.")
        return redirect("evidence_list")

    return render(
        request,
        "evidence/evidence_edit.html",
        {"evidence": response.json()},
    )


@role_required(*EVIDENCE_VERIFY_ROLES)
def evidence_verify_view(request, evidence_id):
    token = request.session.get("access_token")

    if request.method != "POST":
        return redirect("evidence_list")

    payload = {
        "verification_status": request.POST.get(
            "verification_status"
        ),
        "verified_by": request.POST.get(
            "verified_by", ""
        ).strip(),
        "verification_notes": request.POST.get(
            "verification_notes", ""
        ).strip() or None,
    }

    response = api_request(
        "PATCH",
        f"/evidence/{evidence_id}/verification",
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
        messages.success(
            request,
            "Evidence verification updated successfully.",
        )

    else:
        try:
            detail = response.json().get(
                "detail",
                "Unable to update verification.",
            )
        except ValueError:
            detail = "Unable to update verification."

        messages.error(request, str(detail))

    return redirect("evidence_list")


@role_required(*EVIDENCE_MANAGE_ROLES)
def evidence_delete_view(request, evidence_id):
    token = request.session.get("access_token")

    if request.method != "POST":
        return redirect("evidence_list")

    response = api_request(
        "DELETE",
        f"/evidence/{evidence_id}",
        token=token,
    )

    if response is None:
        messages.error(request, "Unable to connect to the API.")

    elif response.status_code == 401:
        request.session.flush()
        messages.error(request, "Session expired. Please log in again.")
        return redirect("login")

    elif response.status_code == 204:
        messages.success(request, "Evidence deleted successfully.")

    else:
        messages.error(request, "Unable to delete evidence.")

    return redirect("evidence_list")
