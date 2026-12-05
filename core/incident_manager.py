from datetime import datetime

from database.db_manager import save_incident


def create_incident(
    metrics,
    investigation,
    recovery,
    verification,
    incident_source="LOCAL",
    cloud_health=None,
    cloud_recovery=None
):

    cloud_health = cloud_health or {}
    cloud_recovery = cloud_recovery or {}

    recovery_success = recovery.get("success", False)

    verification_success = verification.get(
        "verified",
        False
    )

    incident = {

        "timestamp": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        "severity": investigation["severity"],

        "root_cause": investigation["root_cause"],

        "cpu": metrics.get("cpu", 0),

        "memory": metrics.get("memory", 0),

        "disk": metrics.get("disk", 0),

        "recovery_status": (
            "SUCCESS"
            if recovery_success
            else "FAILED"
        ),

        "verification_status": (
            "VERIFIED"
            if verification_success
            else "NOT VERIFIED"
        ),

        "incident_source": incident_source,

        "cloud_status": cloud_health.get("status"),

        "cloud_http_status": cloud_health.get("http_status"),

        "cloud_response_time": cloud_health.get(
            "response_time_ms"
        ),

        "cloud_recovery_status": (
            "SUCCESS"
            if cloud_recovery.get("success")
            else (
                "FAILED"
                if cloud_recovery
                else None
            )
        )
    }

    save_incident(incident)

    return {
        "verification": verification,
        "incident": incident
    }