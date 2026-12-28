
from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from .api_client import api_request


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            token = request.session.get("access_token")

            if not token:
                return redirect("login")

            response = api_request(
                method="GET",
                endpoint="/auth/me",
                token=token,
            )

            if response is None:
                messages.error(
                    request,
                    "Unable to connect to the API server.",
                )
                return redirect("login")

            if response.status_code == 401:
                request.session.flush()
                messages.error(
                    request,
                    "Your session has expired. Please log in again.",
                )
                return redirect("login")

            if response.status_code != 200:
                messages.error(
                    request,
                    "Unable to verify your account permissions.",
                )
                return redirect("dashboard")

            try:
                user = response.json()
            except ValueError:
                messages.error(
                    request,
                    "Unable to verify your account permissions.",
                )
                return redirect("dashboard")

            user_role = user.get("role")

            # Refresh verified user information in the session.
            request.session["role"] = user_role
            request.session["user_id"] = user.get("id")
            request.session["email"] = user.get("email")

            if user_role not in allowed_roles:
                messages.error(
                    request,
                    "You do not have permission to access this page.",
                )
                return redirect("dashboard")

            request.current_api_user = user

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator
