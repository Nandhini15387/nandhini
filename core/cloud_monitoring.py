import json
import time
import urllib.request
import urllib.error

import streamlit as st


def get_cloud_configuration():
    """Read cloud connection details from local Streamlit secrets."""

    try:
        base_url = st.secrets["CLOUD_SERVICE_URL"].rstrip("/")
        token = st.secrets["CLOUD_SERVICE_TOKEN"]

        return base_url, token

    except Exception:
        return None, None


def cloud_request(endpoint, method="GET", approved=False):
    """
    Communicate with the SENTINEL-X cloud test service.

    Control operations require explicit approval.
    Only the deployed test service is modified.
    """

    base_url, token = get_cloud_configuration()

    if not base_url or not token:
        return {
            "success": False,
            "status": "CONFIGURATION ERROR",
            "message": "Cloud configuration is missing.",
            "response_time_ms": None,
            "data": None
        }

    if method == "POST" and not approved:
        return {
            "success": False,
            "status": "APPROVAL REQUIRED",
            "message": "Explicit approval is required.",
            "response_time_ms": None,
            "data": None
        }

    url = f"{base_url}/{endpoint.lstrip('/')}"

    request = urllib.request.Request(
        url,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
    )

    start_time = time.perf_counter()

    try:

        with urllib.request.urlopen(request, timeout=20) as response:

            response_time = round(
                (time.perf_counter() - start_time) * 1000,
                2
            )

            data = json.loads(response.read().decode("utf-8"))

            return {
                "success": response.status == 200,
                "status": data.get("status", "UNKNOWN"),
                "message": data.get("message", "Request completed."),
                "response_time_ms": response_time,
                "data": data,
                "http_status": response.status
            }

    except urllib.error.HTTPError as error:

        response_time = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        try:
            data = json.loads(error.read().decode("utf-8"))
        except Exception:
            data = {}

        return {
            "success": False,
            "status": data.get("status", "HTTP ERROR"),
            "message": data.get("error", str(error)),
            "response_time_ms": response_time,
            "data": data,
            "http_status": error.code
        }

    except Exception as error:

        response_time = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        return {
            "success": False,
            "status": "CONNECTION ERROR",
            "message": str(error),
            "response_time_ms": response_time,
            "data": None,
            "http_status": None
        }


def get_cloud_health():

    return cloud_request("/health")


def inject_cloud_failure(approved=False):

    return cloud_request(
        "/simulate-failure",
        method="POST",
        approved=approved
    )


def recover_cloud_service(approved=False):

    return cloud_request(
        "/recover",
        method="POST",
        approved=approved
    )


def verify_cloud_recovery():

    result = get_cloud_health()

    return {
        "verified": (
            result["success"]
            and result["status"] == "HEALTHY"
        ),
        "message": result["message"],
        "data": result["data"]
    }