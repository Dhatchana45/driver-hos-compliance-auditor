import requests

from django.conf import settings


def api_request(
    method,
    endpoint,
    token=None,
    data=None,
    params=None,
    form_data=False,
):
    url = f"{settings.FASTAPI_BASE_URL}{endpoint}"

    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        request_kwargs = {
            "method": method,
            "url": url,
            "headers": headers,
            "params": params,
            "timeout": 15,
        }

        if form_data:
            request_kwargs["data"] = data
        else:
            request_kwargs["json"] = data

        return requests.request(**request_kwargs)

    except requests.RequestException:
        return None